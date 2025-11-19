# -*- coding: utf-8 -*-

import time
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date, datetime, timedelta


class InventoryProductAdjustment(models.Model):
    _name = "inventory.product.adjustment"
    _description = "Inventory Product Adjustment"


    name = fields.Char(string='Name')
    date = fields.Date(string='Date')
    description = fields.Text(string='Description')

    branch_id = fields.Many2one('aam.branch', string="Branch", default=lambda self: self.env.user.branch_id.id)
    gift_product_id = fields.Many2one("product.product", string="Product For")
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, default=lambda self: self.env.user.employee_id.id)
    unit_cost = fields.Float(string="Unit Cost",digits=(12, 3))
    adjustment_line_ids = fields.One2many('inventory.product.adjustment.line', 'production_adjustment_id', string='Lines')
    gift_adjustment_id = fields.Many2one("stock.picking", string="Gift Adjustment")
    state = fields.Selection([('draft', 'Draft'),
                              ('deliver', 'Delivery Sent')], string="Status", default='draft')

    group_id = fields.Many2one("product.group", string="Group")
    inventory_id = fields.Many2one('stock.inventory', string="Inventory Adjustment")
    adjustment_type = fields.Selection([('out','Stock-Out'),('in','Stock-In')],string="Transfer Type", readonly='1', default='in')



    def action_validate_adjustment(self):
        inventory = self.env['stock.inventory'].create({
            'name': 'Production Adjustment - ' + str(self.date),
            'branch_id': self.branch_id.id,
            'location_ids': [(6,0,self.branch_id.location_id.ids)],
        })

        for item in self.adjustment_line_ids:
            if self.adjustment_type == 'in':
                prod_lot_id = self.env['stock.production.lot'].create({
                    'name': item.prod_lot_name,
                    'product_id': item.product_id.id,
                    'unit_cost': item.unit_cost,
                    'company_id': self.env.company.id,
                    })
                item.prod_lot_id = prod_lot_id.id

            if item.prod_lot_id:
                quants = self.env['stock.quant'].search([('lot_id', '=', item.prod_lot_id.id)])
                for quant in quants:
                    quant.unit_cost = item.product_id.standard_price

            if self.adjustment_type == 'out':
                existing_line = self.env['stock.inventory.line'].search([('inventory_id','=',inventory.id),('product_id','=',item.product_id.id),('prod_lot_id','=',item.prod_lot_id.id)])
                if existing_line:
                    existing_line.product_qty = existing_line.product_qty - item.quantity
                else:
                    theoretical_qty = item.product_id.get_theoretical_quantity(
                        item.product_id.id,
                        self.branch_id.location_id.id,
                        lot_id=item.prod_lot_id.id,
                        package_id=False,
                        owner_id=False,
                        to_uom=item.product_id.uom_id.id,
                    )
                    new_qty = theoretical_qty - item.quantity
                    self.env['stock.inventory.line'].create({
                        'product_id': item.product_id.id,
                        'product_uom_id': item.product_id.uom_id.id,
                        'product_qty': new_qty,
                        'location_id': self.branch_id.location_id.id,
                        'prod_lot_id': item.prod_lot_id.id,
                        'inventory_id': inventory.id,
                        })
            else:
                theoretical_qty = item.product_id.get_theoretical_quantity(
                    item.product_id.id,
                    self.branch_id.location_id.id,
                    lot_id=item.prod_lot_id.id,
                    package_id=False,
                    owner_id=False,
                    to_uom=item.product_id.uom_id.id,
                )
                new_qty = theoretical_qty + item.quantity
                self.env['stock.inventory.line'].create({
                    'product_id': item.product_id.id,
                    'product_uom_id': item.product_id.uom_id.id,
                    'product_qty': new_qty,
                    'location_id': self.branch_id.location_id.id,
                    'prod_lot_id': item.prod_lot_id.id,
                    'unit_cost': item.unit_cost,
                    'inventory_id': inventory.id,
                    })
        try:
            inventory.action_start()
            inventory.action_validate()
        except Exception as e:
            raise UserError(_(e))

        self.inventory_id = inventory.id
        self.state = 'deliver'




class InventoryProductAdjustmentLine(models.Model):
    _name = "inventory.product.adjustment.line"
    _description = "Inventory Product Adjustment Lines"

    product_id = fields.Many2one("product.product", string="Product")
    group_id = fields.Many2one("product.group", string="Group")
    uom_id = fields.Many2one("uom.uom", string="Unit(s)", related="product_id.uom_id")
    quantity = fields.Float("Quantity", digits='Product Unit of Measure',)
    unit_cost = fields.Float(string="Unit Cost",digits=(12, 3))
    production_adjustment_id = fields.Many2one('inventory.product.adjustment', string="Transfer")
    prod_lot_id = fields.Many2one('stock.production.lot', string="Lot/Serial")
    prod_lot_name = fields.Char(string="Lot/Serial")

    def action_create_lot(self):
        pass

    @api.onchange('unit_cost')
    def _onchange_unit_cost(self):
        for line in self:
            if line.product_id:
                line.product_id.standard_price = line.unit_cost

class QuantAdjustment(models.Model):
    _inherit = "stock.quant"

    total_cost = fields.Monetary(string="Value", currency_field='currency_id', compute='_compute_total_cost', store=True)
    unit_cost = fields.Float(string="Unit Cost",digits=(12, 3))

    @api.depends('unit_cost', 'available_quantity')
    def _compute_total_cost(self):
        for record in self:
            record.total_cost = record.unit_cost * record.available_quantity

    @api.onchange('unit_cost')
    def _onchange_unit_cost(self):
        for record in self:
            if record.lot_id:
                record.lot_id.write({'unit_cost': record.unit_cost})




class UnitCostAdd(models.Model):
    _inherit = "stock.production.lot"

    unit_cost = fields.Float(string="Unit Cost",digits=(12, 3))


class InventoryLine(models.Model):
    _inherit = "stock.inventory.line"

    unit_cost = fields.Float(string="Unit Cost",digits=(12, 3))

# access_inventory_product_adjustment,inventory_product_adjustment,model_inventory_product_adjustment,,1,1,1,1
# access_inventory_product_adjustment_line,inventory_product_adjustment_line,model_inventory_product_adjustment_line,,1,1,1,1
