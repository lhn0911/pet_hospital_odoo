from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date


class PetBooking(models.Model):
    _name = 'pet.booking'
    _description = 'Phiếu dịch vụ thú cưng'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'booking_date desc, id desc'

    name = fields.Char(string='Số phiếu', required=True, copy=False, readonly=True,
                       default=lambda self: 'New', tracking=True)

    # Thông tin khách hàng và thú cưng
    partner_id = fields.Many2one('res.partner', string='Khách hàng', required=True,
                                 tracking=True)
    pet_id = fields.Many2one('pet.pet', string='Thú cưng', required=True,
                             domain="[('owner_id', '=', partner_id)]", tracking=True)

    # Thông tin booking
    booking_date = fields.Date(string='Ngày đặt', required=True,
                               default=fields.Date.today, tracking=True)
    scheduled_date = fields.Datetime(
        string='Ngày hẹn thực hiện', tracking=True)

    # Chi tiết dịch vụ
    booking_line_ids = fields.One2many('pet.booking.line', 'booking_id',
                                       string='Chi tiết dịch vụ')

    # Tổng tiền
    amount_untaxed = fields.Float(string='Tổng tiền', compute='_compute_total',
                                  store=True, tracking=True)
    amount_tax = fields.Float(string='Thuế', default=0.0)
    amount_total = fields.Float(string='Tổng cộng', compute='_compute_total',
                                store=True, tracking=True)

    # Thông tin khác
    user_id = fields.Many2one('res.users', string='Nhân viên phụ trách',
                              default=lambda self: self.env.user, tracking=True)
    notes = fields.Text(string='Ghi chú')

    # Trạng thái
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Đã xác nhận'),
        ('in_progress', 'Đang thực hiện'),
        ('done', 'Hoàn thành'),
        ('cancelled', 'Đã hủy')
    ], string='Trạng thái', default='draft', tracking=True)

    # SQL Constraints
    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Số phiếu phải duy nhất!')
    ]

    @api.model
    def create(self, vals):
        """Tự động tạo số phiếu"""
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code(
                'pet.booking') or 'New'
        return super(PetBooking, self).create(vals)

    @api.depends('booking_line_ids', 'booking_line_ids.subtotal', 'amount_tax')
    def _compute_total(self):
        """Tính tổng tiền từ các dòng chi tiết"""
        for booking in self:
            amount_untaxed = sum(booking.booking_line_ids.mapped('subtotal'))
            booking.amount_untaxed = amount_untaxed
            booking.amount_total = amount_untaxed + booking.amount_tax

    @api.constrains('booking_date')
    def _check_booking_date(self):
        """Chặn không cho chọn ngày đặt trong quá khứ"""
        for booking in self:
            if booking.booking_date and booking.booking_date < date.today():
                raise ValidationError('Ngày đặt không được ở trong quá khứ!')

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        """Khi chọn khách hàng, gợi ý danh sách thú cưng"""
        if self.partner_id:
            # Reset pet nếu không thuộc về khách hàng này
            if self.pet_id and self.pet_id.owner_id != self.partner_id:
                self.pet_id = False

            # Tự động chọn pet đầu tiên nếu khách chỉ có 1 con
            pets = self.env['pet.pet'].search(
                [('owner_id', '=', self.partner_id.id)])
            if len(pets) == 1:
                self.pet_id = pets[0]
        else:
            self.pet_id = False

    def action_confirm(self):
        """Xác nhận phiếu"""
        self.write({'state': 'confirmed'})

    def action_start(self):
        """Bắt đầu thực hiện"""
        self.write({'state': 'in_progress'})

    def action_done(self):
        """Hoàn thành"""
        self.write({'state': 'done'})

    def action_cancel(self):
        """Hủy phiếu"""
        self.write({'state': 'cancelled'})

    def action_draft(self):
        """Chuyển về nháp"""
        self.write({'state': 'draft'})


class PetBookingLine(models.Model):
    _name = 'pet.booking.line'
    _description = 'Chi tiết dịch vụ'
    _order = 'sequence, id'

    booking_id = fields.Many2one('pet.booking', string='Phiếu dịch vụ',
                                 required=True, ondelete='cascade')
    sequence = fields.Integer(string='Thứ tự', default=10)

    # Thông tin dịch vụ
    product_id = fields.Many2one('product.product', string='Dịch vụ',
                                 required=True,
                                 domain=[('is_pet_service', '=', True)])
    name = fields.Text(string='Mô tả', required=True)

    # Số lượng và giá
    product_uom_qty = fields.Float(
        string='Số lượng', default=1.0, required=True)
    product_uom = fields.Many2one('uom.uom', string='ĐVT',
                                  related='product_id.uom_id', readonly=True)
    price_unit = fields.Float(
        string='Đơn giá', required=True, digits='Product Price')

    # Thành tiền
    subtotal = fields.Float(string='Thành tiền', compute='_compute_subtotal',
                            store=True, digits='Product Price')

    # Ghi chú
    notes = fields.Char(string='Ghi chú')

    # Display type cho section và note
    display_type = fields.Selection([
        ('line_section', 'Section'),
        ('line_note', 'Note')
    ], string='Display Type', default=False)

    @api.depends('product_uom_qty', 'price_unit')
    def _compute_subtotal(self):
        """Tính thành tiền = Số lượng * Đơn giá"""
        for line in self:
            if line.display_type:
                line.subtotal = 0.0
            else:
                line.subtotal = line.product_uom_qty * line.price_unit

    @api.constrains('product_uom_qty')
    def _check_quantity(self):
        """Số lượng phải lớn hơn 0"""
        for line in self:
            if not line.display_type and line.product_uom_qty <= 0:
                raise ValidationError('Số lượng dịch vụ phải lớn hơn 0!')

    @api.onchange('product_id')
    def _onchange_product_id(self):
        """Khi chọn dịch vụ, tự động điền giá và mô tả"""
        if self.product_id:
            # Tự động điền giá niêm yết
            self.price_unit = self.product_id.list_price

            # Tự động điền mô tả
            self.name = self.product_id.name

            # Nếu dịch vụ có description, thêm vào
            if self.product_id.description_sale:
                self.name = self.product_id.description_sale

    @api.onchange('product_uom_qty', 'price_unit')
    def _onchange_amounts(self):
        """Trigger tính lại subtotal khi thay đổi số lượng hoặc đơn giá"""
        # Computed field sẽ tự động tính lại
        pass
