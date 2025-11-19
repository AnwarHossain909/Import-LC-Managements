from odoo import models, fields, api, _

class LcPiNumber(models.Model):
    _name = "lc.pi.number"
    _description = "LC PI Number"
    _rec_name = 'name'

    name = fields.Char(string="Name",required=True)  
    lc_cost_id = fields.Many2one('cost.analysis', string='Lc Cost')
    