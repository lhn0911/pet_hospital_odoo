from odoo import models, fields, api


class ResPartner(models.Model):
    _inherit = 'res.partner'

    pet_ids = fields.One2many('pet.pet', 'owner_id', string='Thú cưng')
    pet_count = fields.Integer(
        string='Số lượng thú cưng', compute='_compute_pet_count')
    is_pet_owner = fields.Boolean(
        string='Là chủ nuôi thú cưng', compute='_compute_is_pet_owner', store=True)

    @api.depends('pet_ids')
    def _compute_pet_count(self):
        """Đếm số lượng thú cưng của chủ"""
        for partner in self:
            partner.pet_count = len(partner.pet_ids)

    @api.depends('pet_ids')
    def _compute_is_pet_owner(self):
        """Xác định có phải chủ nuôi thú cưng không"""
        for partner in self:
            partner.is_pet_owner = bool(partner.pet_ids)

    def action_view_pets(self):
        """Mở danh sách thú cưng của chủ"""
        self.ensure_one()
        return {
            'name': f'Thú cưng của {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'pet.pet',
            'view_mode': 'tree,form',
            'domain': [('owner_id', '=', self.id)],
            'context': {'default_owner_id': self.id},
        }
