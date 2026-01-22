from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta


class PetAppointment(models.Model):
    _name = 'pet.appointment'
    _description = 'Đặt lịch hẹn thú cưng'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'appointment_date desc, id desc'

    name = fields.Char(
        string='Mã lịch hẹn',
        required=True,
        copy=False,
        readonly=True,
        default='New',
        tracking=True
    )

    # Thông tin cơ bản
    pet_id = fields.Many2one('pet.pet', string='Thú cưng',
                             required=True, tracking=True)
    owner_id = fields.Many2one('res.partner', string='Chủ nuôi',
                               related='pet_id.owner_id', store=True, readonly=True)

    # Thông tin lịch hẹn
    appointment_date = fields.Datetime(string='Ngày giờ hẹn', required=True,
                                       tracking=True, index=True)
    duration = fields.Float(string='Thời gian dự kiến (giờ)', default=1.0)
    end_date = fields.Datetime(string='Giờ kết thúc', compute='_compute_end_date',
                               store=True)

    # Loại dịch vụ
    service_ids = fields.Many2many('product.product', string='Dịch vụ đặt hẹn',
                                   domain=[('is_pet_service', '=', True)],
                                   required=True)
    service_type = fields.Selection([
        ('checkup', 'Khám bệnh'),
        ('vaccination', 'Tiêm phòng'),
        ('grooming', 'Spa/Làm đẹp'),
        ('surgery', 'Phẫu thuật'),
        ('emergency', 'Cấp cứu'),
        ('other', 'Khác')
    ], string='Loại lịch hẹn', required=True, tracking=True)

    # Bác sĩ phụ trách
    veterinarian_id = fields.Many2one(
        'res.users', string='Bác sĩ phụ trách', tracking=True)

    # Thông tin khác
    reason = fields.Text(string='Lý do đặt lịch', required=True)
    notes = fields.Text(string='Ghi chú')

    # Trạng thái
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Đã xác nhận'),
        ('in_progress', 'Đang thực hiện'),
        ('done', 'Hoàn thành'),
        ('cancelled', 'Đã hủy'),
        ('no_show', 'Không đến')
    ], string='Trạng thái', default='draft', tracking=True)

    # Màu sắc cho calendar view
    color = fields.Integer(string='Màu')

    # Reminder
    reminder_sent = fields.Boolean(string='Đã gửi nhắc nhở', default=False)

    _sql_constraints = [
        ('check_appointment_date',
         'CHECK(appointment_date >= CURRENT_DATE)',
         'Ngày hẹn phải từ hôm nay trở đi!')
    ]

    @api.model
    def create(self, vals):
        """Tự động tạo mã lịch hẹn"""
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code(
                'pet.appointment') or 'New'
        return super(PetAppointment, self).create(vals)

    @api.depends('appointment_date', 'duration')
    def _compute_end_date(self):
        """Tính giờ kết thúc dựa trên giờ bắt đầu và thời lượng"""
        for appointment in self:
            if appointment.appointment_date and appointment.duration:
                appointment.end_date = appointment.appointment_date + \
                    timedelta(hours=appointment.duration)
            else:
                appointment.end_date = False

    @api.constrains('appointment_date', 'veterinarian_id')
    def _check_veterinarian_availability(self):
        """Kiểm tra bác sĩ có bận trong khung giờ này không"""
        for appointment in self:
            if appointment.veterinarian_id and appointment.appointment_date:
                # Tìm các lịch hẹn trùng giờ của cùng bác sĩ
                overlapping = self.search([
                    ('id', '!=', appointment.id),
                    ('veterinarian_id', '=', appointment.veterinarian_id.id),
                    ('state', 'in', ['confirmed', 'in_progress']),
                    ('appointment_date', '<', appointment.end_date),
                    ('end_date', '>', appointment.appointment_date)
                ])
                if overlapping:
                    raise ValidationError(
                        _('Bác sĩ %s đã có lịch hẹn trong khung giờ này!') %
                        appointment.veterinarian_id.name
                    )

    @api.onchange('pet_id')
    def _onchange_pet_id(self):
        """Tự động điền thông tin khi chọn thú cưng"""
        if self.pet_id:
            # Có thể tự động chọn bác sĩ từ lịch sử khám trước
            last_history = self.env['pet.medical.history'].search([
                ('pet_id', '=', self.pet_id.id)
            ], limit=1, order='visit_date desc')
            if last_history:
                self.veterinarian_id = last_history.veterinarian_id

    @api.onchange('service_ids')
    def _onchange_service_ids(self):
        """Tự động tính thời gian dự kiến từ dịch vụ"""
        if self.service_ids:
            total_duration = sum(self.service_ids.mapped('duration'))
            if total_duration > 0:
                self.duration = total_duration

    def action_confirm(self):
        """Xác nhận lịch hẹn"""
        self.write({'state': 'confirmed'})

    def action_start(self):
        """Bắt đầu thực hiện"""
        self.write({'state': 'in_progress'})

    def action_complete(self):
        """Hoàn thành và tạo hồ sơ khám bệnh"""
        self.ensure_one()
        # Tạo hồ sơ khám bệnh từ lịch hẹn
        medical_history = self.env['pet.medical.history'].create({
            'pet_id': self.pet_id.id,
            'visit_date': fields.Datetime.now(),
            'veterinarian_id': self.veterinarian_id.id,
            'service_ids': [(6, 0, self.service_ids.ids)],
            'symptoms': self.reason,
            'notes': self.notes,
        })
        self.write({'state': 'done'})

        # Mở form hồ sơ khám bệnh
        return {
            'name': _('Hồ sơ khám bệnh'),
            'type': 'ir.actions.act_window',
            'res_model': 'pet.medical.history',
            'res_id': medical_history.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_cancel(self):
        """Hủy lịch hẹn"""
        self.write({'state': 'cancelled'})

    def action_no_show(self):
        """Đánh dấu không đến"""
        self.write({'state': 'no_show'})

    def action_send_reminder(self):
        """Gửi email nhắc nhở (placeholder)"""
        # TODO: Implement email reminder
        self.write({'reminder_sent': True})

    @api.onchange('veterinarian_id')
    def _onchange_veterinarian_color(self):
        for rec in self:
            if rec.veterinarian_id:
                rec.color = rec.veterinarian_id.id % 12
