from odoo import models, fields, api
from datetime import timedelta


class PetVaccination(models.Model):
    _name = 'pet.vaccination'
    _description = 'Sổ tiêm chủng thú cưng'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'vaccination_date desc'

    name = fields.Char(string='Tên vacxin', required=True, tracking=True)
    pet_id = fields.Many2one('pet.pet', string='Thú cưng',
                             required=True, ondelete='cascade')
    vaccination_date = fields.Date(
        string='Ngày tiêm', required=True, default=fields.Date.today, tracking=True)
    next_vaccination_date = fields.Date(string='Ngày tái chủng', tracking=True)
    vaccine_type = fields.Selection([
        ('rabies', 'Dại'),
        ('dhpp', 'DHPP (Chó)'),
        ('fvrcp', 'FVRCP (Mèo)'),
        ('bordetella', 'Ho cũi chó'),
        ('feline_leukemia', 'Bạch cầu mèo'),
        ('other', 'Khác')
    ], string='Loại vacxin', required=True, tracking=True)

    veterinarian_id = fields.Many2one(
        'res.users', string='Bác sĩ thú y', tracking=True)
    batch_number = fields.Char(string='Số lô', tracking=True)
    manufacturer = fields.Char(string='Nhà sản xuất')
    dosage = fields.Char(string='Liều lượng')
    notes = fields.Text(string='Ghi chú')
    state = fields.Selection([
        ('scheduled', 'Đã lên lịch'),
        ('done', 'Đã tiêm'),
        ('expired', 'Quá hạn')
    ], string='Trạng thái', default='scheduled', tracking=True)

    @api.onchange('vaccination_date', 'vaccine_type')
    def _onchange_vaccination_date(self):
        """Tự động tính ngày tái chủng dựa vào loại vacxin"""
        if self.vaccination_date and self.vaccine_type:
            # Cấu hình khoảng thời gian tái chủng cho từng loại vacxin (tháng)
            intervals = {
                'rabies': 12,
                'dhpp': 12,
                'fvrcp': 12,
                'bordetella': 6,
                'feline_leukemia': 12,
                'other': 12
            }
            months = intervals.get(self.vaccine_type, 12)
            self.next_vaccination_date = self.vaccination_date + \
                timedelta(days=months * 30)

    def action_mark_done(self):
        """Đánh dấu đã tiêm"""
        self.write({'state': 'done'})

    def action_mark_expired(self):
        """Đánh dấu quá hạn"""
        self.write({'state': 'expired'})


class PetMedicalHistory(models.Model):
    _name = 'pet.medical.history'
    _description = 'Lịch sử khám bệnh'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'visit_date desc, id desc'

    name = fields.Char(string='Mã khám', required=True, copy=False, readonly=True,
                       default=lambda self: 'New', tracking=True)
    pet_id = fields.Many2one('pet.pet', string='Thú cưng',
                             required=True, ondelete='cascade')
    visit_date = fields.Datetime(string='Ngày khám', required=True,
                                 default=fields.Datetime.now, tracking=True)

    # Thông tin khám bệnh
    symptoms = fields.Text(string='Triệu chứng', required=True, tracking=True)
    diagnosis = fields.Text(string='Chẩn đoán', tracking=True)
    treatment = fields.Text(string='Phương pháp điều trị', tracking=True)
    prescription = fields.Text(string='Đơn thuốc')

    # Chỉ số sinh học
    temperature = fields.Float(string='Nhiệt độ (°C)', digits=(4, 1))
    weight = fields.Float(string='Cân nặng (kg)', digits=(6, 2))
    heart_rate = fields.Integer(string='Nhịp tim (bpm)')
    respiratory_rate = fields.Integer(string='Nhịp thở (lần/phút)')

    # Thông tin bác sĩ
    veterinarian_id = fields.Many2one('res.users', string='Bác sĩ phụ trách',
                                      required=True, tracking=True,
                                      default=lambda self: self.env.user)

    # Chi phí
    service_ids = fields.Many2many('product.product', string='Dịch vụ sử dụng',
                                   domain=[('is_pet_service', '=', True)])
    total_cost = fields.Float(string='Tổng chi phí', compute='_compute_total_cost',
                              store=True, tracking=True)

    # Hẹn tái khám
    next_visit_date = fields.Date(string='Ngày tái khám')

    notes = fields.Text(string='Ghi chú khác')
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('in_progress', 'Đang khám'),
        ('done', 'Hoàn thành'),
        ('cancelled', 'Hủy')
    ], string='Trạng thái', default='draft', tracking=True)

    @api.model
    def create(self, vals):
        """Tự động tạo mã khám bệnh"""
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code(
                'pet.medical.history') or 'New'
        return super(PetMedicalHistory, self).create(vals)

    @api.depends('service_ids', 'service_ids.list_price')
    def _compute_total_cost(self):
        """Tính tổng chi phí từ dịch vụ"""
        for record in self:
            record.total_cost = sum(record.service_ids.mapped('list_price'))

    def action_start_examination(self):
        """Bắt đầu khám"""
        self.write({'state': 'in_progress'})

    def action_complete(self):
        """Hoàn thành khám"""
        self.write({'state': 'done'})

    def action_cancel(self):
        """Hủy lịch khám"""
        self.write({'state': 'cancelled'})
