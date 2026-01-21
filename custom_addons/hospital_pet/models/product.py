from odoo import models, fields, api


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    is_pet_service = fields.Boolean(
        string='Là dịch vụ thú cưng',
        help='Đánh dấu sản phẩm này là dịch vụ dành cho thú cưng (Spa, Khám bệnh, ...)'
    )

    pet_service_type = fields.Selection([
        ('checkup', 'Khám bệnh'),
        ('vaccination', 'Tiêm phòng'),
        ('grooming', 'Spa/Làm đẹp'),
        ('surgery', 'Phẫu thuật'),
        ('dental', 'Chăm sóc răng miệng'),
        ('other', 'Khác')
    ], string='Loại dịch vụ')

    duration = fields.Float(
        string='Thời gian thực hiện (giờ)',
        help='Thời gian dự kiến để hoàn thành dịch vụ'
    )

    @api.onchange('is_pet_service')
    def _onchange_is_pet_service(self):
        """Khi bỏ chọn dịch vụ thú cưng, xóa các thông tin liên quan"""
        if not self.is_pet_service:
            self.pet_service_type = False
            self.duration = 0.0
