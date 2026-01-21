from odoo import models, fields, api
from datetime import date
from dateutil.relativedelta import relativedelta


class PetPet(models.Model):
    _name = 'pet.pet'
    _description = 'Thú cưng'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    name = fields.Char(string='Tên thú cưng', required=True, tracking=True)
    image = fields.Image(string='Hình ảnh', max_width=1024, max_height=1024)
    dob = fields.Date(string='Ngày sinh', tracking=True)
    age = fields.Char(string='Tuổi', compute='_compute_age', store=True)

    # Thông tin loại và giống
    pet_type_id = fields.Many2one(
        'pet.type', string='Loại', required=True, tracking=True)
    pet_breed_id = fields.Many2one('pet.breed', string='Giống',
                                   domain="[('pet_type_id', '=', pet_type_id)]",
                                   tracking=True)

    # Thông tin chủ nuôi
    owner_id = fields.Many2one(
        'res.partner', string='Chủ nuôi', required=True, tracking=True)
    owner_phone = fields.Char(string='Số điện thoại',
                              related='owner_id.phone', readonly=True)
    owner_mobile = fields.Char(
        string='Di động', related='owner_id.mobile', readonly=True)
    owner_address = fields.Char(
        string='Địa chỉ', compute='_compute_owner_address', store=True)

    # Thông tin khác
    gender = fields.Selection([
        ('male', 'Đực'),
        ('female', 'Cái'),
        ('unknown', 'Chưa rõ')
    ], string='Giới tính', default='unknown', tracking=True)

    color = fields.Char(string='Màu sắc')
    weight = fields.Float(string='Cân nặng (kg)', digits=(6, 2))
    notes = fields.Text(string='Ghi chú')

    active = fields.Boolean(string='Hoạt động', default=True)

    # Mã thú cưng tự động
    code = fields.Char(string='Mã thú cưng', required=True, copy=False, readonly=True,
                       default=lambda self: 'New', tracking=True)

    # Y tế và lịch sử
    vaccination_ids = fields.One2many(
        'pet.vaccination', 'pet_id', string='Lịch sử tiêm chủng')
    medical_history_ids = fields.One2many(
        'pet.medical.history', 'pet_id', string='Lịch sử khám bệnh')
    appointment_ids = fields.One2many(
        'pet.appointment', 'pet_id', string='Lịch hẹn')
    booking_ids = fields.One2many(
        'pet.booking', 'pet_id', string='Lịch sử giao dịch')

    # Đếm số lượng
    vaccination_count = fields.Integer(
        string='Số lần tiêm', compute='_compute_vaccination_count')
    medical_count = fields.Integer(
        string='Số lần khám', compute='_compute_medical_count')
    appointment_count = fields.Integer(
        string='Số lịch hẹn', compute='_compute_appointment_count')
    booking_count = fields.Integer(
        string='Số giao dịch', compute='_compute_booking_count')
    # Field để update từ booking
    spa_count = fields.Integer(string='Số lần Spa', default=0)

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Mã thú cưng phải duy nhất!')
    ]

    @api.model
    def create(self, vals):
        """Tự động tạo mã thú cưng"""
        if vals.get('code', 'New') == 'New':
            vals['code'] = self.env['ir.sequence'].next_by_code(
                'pet.pet') or 'New'
        return super(PetPet, self).create(vals)

    @api.depends('vaccination_ids')
    def _compute_vaccination_count(self):
        """Đếm số lần tiêm chủng"""
        for pet in self:
            pet.vaccination_count = len(pet.vaccination_ids)

    @api.depends('medical_history_ids')
    def _compute_medical_count(self):
        """Đếm số lần khám bệnh"""
        for pet in self:
            pet.medical_count = len(pet.medical_history_ids)

    @api.depends('appointment_ids')
    def _compute_appointment_count(self):
        """Đếm số lịch hẹn"""
        for pet in self:
            pet.appointment_count = len(pet.appointment_ids)

    @api.depends('booking_ids')
    def _compute_booking_count(self):
        """Đếm số giao dịch"""
        for pet in self:
            pet.booking_count = len(pet.booking_ids)

    def action_view_vaccinations(self):
        """Xem lịch sử tiêm chủng"""
        self.ensure_one()
        return {
            'name': f'Lịch sử tiêm chủng - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'pet.vaccination',
            'view_mode': 'tree,form',
            'domain': [('pet_id', '=', self.id)],
            'context': {'default_pet_id': self.id},
        }

    def action_view_medical_history(self):
        """Xem lịch sử khám bệnh"""
        self.ensure_one()
        return {
            'name': f'Lịch sử khám bệnh - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'pet.medical.history',
            'view_mode': 'tree,form',
            'domain': [('pet_id', '=', self.id)],
            'context': {'default_pet_id': self.id},
        }

    def action_view_appointments(self):
        """Xem lịch hẹn"""
        self.ensure_one()
        return {
            'name': f'Lịch hẹn - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'pet.appointment',
            'view_mode': 'tree,form,calendar',
            'domain': [('pet_id', '=', self.id)],
            'context': {'default_pet_id': self.id},
        }

    def action_view_bookings(self):
        """Xem lịch sử giao dịch"""
        self.ensure_one()
        return {
            'name': f'Lịch sử giao dịch - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'pet.booking',
            'view_mode': 'tree,form,kanban',
            'domain': [('pet_id', '=', self.id)],
            'context': {'default_pet_id': self.id, 'default_partner_id': self.owner_id.id},
        }

    @api.depends('dob')
    def _compute_age(self):
        """Tính tuổi tự động từ ngày sinh"""
        for record in self:
            if record.dob:
                today = date.today()
                born = record.dob
                delta = relativedelta(today, born)

                if delta.years > 0:
                    if delta.months > 0:
                        record.age = f"{delta.years} năm {delta.months} tháng"
                    else:
                        record.age = f"{delta.years} năm"
                elif delta.months > 0:
                    record.age = f"{delta.months} tháng"
                else:
                    record.age = f"{delta.days} ngày"
            else:
                record.age = False

    @api.depends('owner_id', 'owner_id.street', 'owner_id.city', 'owner_id.country_id')
    def _compute_owner_address(self):
        """Tự động lấy địa chỉ từ chủ nuôi"""
        for record in self:
            if record.owner_id:
                address_parts = []
                if record.owner_id.street:
                    address_parts.append(record.owner_id.street)
                if record.owner_id.city:
                    address_parts.append(record.owner_id.city)
                if record.owner_id.country_id:
                    address_parts.append(record.owner_id.country_id.name)
                record.owner_address = ', '.join(
                    address_parts) if address_parts else False
            else:
                record.owner_address = False

    @api.onchange('owner_id')
    def _onchange_owner_id(self):
        """Khi chọn chủ nuôi, tự động cập nhật thông tin liên quan"""
        if self.owner_id:
            # Thông tin sẽ tự động fill qua related và computed fields
            # Có thể thêm logic khác nếu cần
            pass

    @api.onchange('pet_type_id')
    def _onchange_pet_type_id(self):
        """Reset giống khi đổi loại"""
        if self.pet_type_id:
            self.pet_breed_id = False
