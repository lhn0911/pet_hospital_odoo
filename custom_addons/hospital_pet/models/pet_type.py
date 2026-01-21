from odoo import models, fields, api


class PetType(models.Model):
    _name = 'pet.type'
    _description = 'Loại thú cưng'
    _order = 'name'

    name = fields.Char(string='Tên loại', required=True)
    code = fields.Char(string='Mã')
    description = fields.Text(string='Mô tả')
    breed_ids = fields.One2many(
        'pet.breed', 'pet_type_id', string='Danh sách giống')
    breed_count = fields.Integer(
        string='Số giống', compute='_compute_breed_count')
    active = fields.Boolean(string='Hoạt động', default=True)

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Tên loại thú cưng phải duy nhất!')
    ]

    @api.depends('breed_ids')
    def _compute_breed_count(self):
        for record in self:
            record.breed_count = len(record.breed_ids)


class PetBreed(models.Model):
    _name = 'pet.breed'
    _description = 'Giống thú cưng'
    _order = 'pet_type_id, name'

    name = fields.Char(string='Tên giống', required=True)
    pet_type_id = fields.Many2one(
        'pet.type', string='Loại', required=True, ondelete='cascade')
    description = fields.Text(string='Mô tả')
    average_weight = fields.Float(
        string='Cân nặng trung bình (kg)', digits=(6, 2))
    average_lifespan = fields.Integer(string='Tuổi thọ trung bình (năm)')
    active = fields.Boolean(string='Hoạt động', default=True)

    _sql_constraints = [
        ('name_type_uniq', 'unique(name, pet_type_id)',
         'Tên giống phải duy nhất trong cùng một loại!')
    ]

    def name_get(self):
        """Hiển thị tên giống kèm loại"""
        result = []
        for record in self:
            name = f"{record.name} ({record.pet_type_id.name})"
            result.append((record.id, name))
        return result
