# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import datetime

class CostAnalysis(models.Model):
    _name = "cost.analysis"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Cost Analysis"
    _rec_name = 'lc_number'

    name = fields.Char(string='Code', copy=False, default="New")
    lc_number = fields.Char(string="LC Number")
    lc_value = fields.Float(string="LC Value", digits=(12, 3))
    initial_date = fields.Date(string="Initial Date")
    validation_date = fields.Date(string="Validation Date")
    margin_rate = fields.Float(string="Margin Rate", default=1, digits=(12, 3))
    margin_amount = fields.Float(string="Margin Amount", digits=(12, 3))
    other_lc_expense = fields.Float(string="Other LC Expense", digits=(12, 3))
    advance_amount = fields.Float(string="Advance Amount", digits=(12, 3))
    partner_id = fields.Many2one('res.partner', string="Vendor", required=True)
    bank_partner_id = fields.Many2one('res.partner', string="Bank Partner", required=True)
    bank_name = fields.Char(string="Bank Name")
    branch_name = fields.Char(string="Branch Name")
    ac_name = fields.Char(string="A/C Name")
    ac_no = fields.Char(string="A/C No")
    currency_id = fields.Many2one('res.currency', string="Currency")
    exchange_rate = fields.Float(string="Exchange Rate", digits=(12, 3))
    lc_value_converted = fields.Float(string="Converted LC Value", digits=(12, 3))
    product_list_ids = fields.One2many('product.list', 'cost_analysis_id')
    expense_area_ids = fields.One2many('external.expenses', 'cost_analysis_id')
    total_price_global = fields.Float(string="Total Cost", compute="_get_calculate_total_price_global", store=True, digits=(12, 3))
    total_expense = fields.Float(string="Total Expense", compute="_get_calculate_total_expense", store=True, digits=(12, 3))
    bank_loan_ids = fields.One2many("bank.loan", "lc_id", string="Bank Loans")
    journal_ids = fields.Many2many("account.move", string="Journal Entries")
    purchase_order_id = fields.Many2one("purchase.order", string="Purchase Order")
    bill_order_id = fields.Many2one("account.move", string="Bill Order")
    is_loan_created = fields.Boolean(string="Loan Created")
    is_advance_paid = fields.Boolean(string="Loan Paid")
    status = fields.Selection([
        ('draft', 'Draft'),
        ('posted', 'Posted'),
        ('po', 'PO Created'),
        ('bill', 'Bill Created')
    ], string="Status", default="draft")
    local_agent_payment = fields.Float("Local Agent Payment", digits=(12, 3))
    local_agent_payment_converted = fields.Float("Local Agent in Local Currency", digits=(12, 3))
    is_local_payment_done = fields.Boolean("is_local_payment_done")
    local_conversion_rate = fields.Float("Conversion Rate", digits=(12, 3))
    advance_paid = fields.Float("Advance Paid", digits=(12, 3))
    local_agent_paid = fields.Float("Local Agent Paid", digits=(12, 3))
    is_expense_paid = fields.Boolean("Is expense Paid")
    expense_paid = fields.Float("expense paid", digits=(12, 3))
    pi_number = fields.Many2many('lc.pi.number', 'lc_cost_id', string='PI Numbers')
    move_id = fields.Many2one('account.move', string='Invoice', readonly=True)
    bill_count = fields.Integer(string="Invoice Count", compute='_get_bill_count')
    all_valivatde_created = fields.Boolean(string="All Validate", default=False)
    
    # New fields for document tracking
    backed_document_model_name = fields.Char(string="Backed Document Model Name")
    related_document_id = fields.Char(string="Related Document ID")
    related_partner = fields.Many2one('res.partner', string="Related Partner")
    my_company = fields.Many2one('res.company', string="My Company", default=lambda self: self.env.company)
    document_history_ids = fields.One2many('document.history', 'cost_analysis_id', string="Document History")
    document_count = fields.Integer(string="Document Count", compute='_compute_document_count')

    @api.depends('document_history_ids')
    def _compute_document_count(self):
        for record in self:
            record.document_count = len(record.document_history_ids)

    @api.onchange('product_list_ids')
    def onchange_product_list_ids(self):
        """Update LC value when product list changes"""
        # Recalculate total when products change
        self._get_calculate_total_price_global()
        
    @api.depends('product_list_ids.price_global')
    def _get_calculate_total_price_global(self):
        for record in self:
            total = sum(record.product_list_ids.mapped('price_global'))
            record.total_price_global = total
            # Also update LC value if needed
            if record.status == 'draft':
                record.lc_value = total

    def generate_bill(self):
        total_amount = sum(self.bank_loan_ids.mapped('loan_amount')) + self.local_agent_payment_converted + self.total_expense
        exchange_rate = total_amount / self.lc_value if self.lc_value else 0

        self.status = 'bill'

        invoice_line_vals = []
        for line in self.product_list_ids:
            unit_price_total = (line.price_global * exchange_rate) / line.quantity if line.quantity else 0
            line_vals = {
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom_id': line.uom.id,
                'price_unit': unit_price_total,
                'quantity': line.quantity,
                'account_id': self.env.company.cost_account_id.id,
            }
            invoice_line_vals.append((0, 0, line_vals))

        invoice_vals = {
            'move_type': 'in_invoice',
            'partner_id': self.partner_id.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': invoice_line_vals,
        }

        vendor_bill_id = self.env['account.move'].create(invoice_vals)
        self.move_id = vendor_bill_id.id
        self.all_valivatde_created = True
        
        # Create document history
        self.create_document_history(
            subject=f"Bill Created - {vendor_bill_id.name}",
            related_model='account.move',
            related_doc_id=vendor_bill_id.name
        )

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'form',
            'res_id': vendor_bill_id.id,
        }

    def _get_bill_count(self):
        for rec in self:
            invoice_ids = self.env['account.move'].search([
                ('partner_id', '=', rec.partner_id.id),
                ('move_type', '=', 'in_invoice')
            ])
            rec.bill_count = len(invoice_ids)

    def action_view_bill(self):
        return {
            'name': _('LC Bill'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'form',
            'res_id': self.move_id.id,
        }

    @api.onchange('local_conversion_rate', 'local_agent_payment')
    def onchange_local_value_exchange_rate_conversion(self):
        self.local_agent_payment_converted = self.local_conversion_rate * self.local_agent_payment

    @api.onchange('lc_value', 'exchange_rate', 'other_lc_expense', 'margin_amount', 'lc_value_converted', 'margin_rate')
    def onchange_lc_value_exchange_rate_conversion(self):
        self.lc_value_converted = self.lc_value * self.exchange_rate
        self.margin_amount = self.lc_value_converted * self.margin_rate
        self.advance_amount = self.other_lc_expense + self.margin_amount

    @api.depends('expense_area_ids.amount')
    def _get_calculate_total_expense(self):
        for record in self:
            record.total_expense = sum(record.expense_area_ids.mapped('amount'))

    def validate_lc_costing(self):
        self.status = 'posted'
        self.create_document_history(subject="LC Costing Validated")

    def adjust_lc_costing(self):
        wizard = self.env['bank.loan.wizard'].create({
            'total_loan_amount': sum(self.bank_loan_ids.mapped('due_amount')),
            'lc_id': self.id,
        })
        return {
            'name': _('Validate Bank LC Value'),
            'type': 'ir.actions.act_window',
            'res_model': 'bank.loan.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new'
        }

    def action_view_purchase_order(self):
        return {
            'name': _('Purchase Order'),
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.order',
            'view_mode': 'form',
            'res_id': self.purchase_order_id.id,
        }

    def action_view_journal(self):
        return {
            'name': _('Journal Entries'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.journal_ids.ids)]
        }
        
    def action_view_document_history(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Document History',
            'res_model': 'document.history',
            'view_mode': 'list,form',
            'domain': [('cost_analysis_id', '=', self.id)],
        }

    def post_all_expenses_button(self):
        if self.is_expense_paid:
            raise UserError(_("No unposted expenses found."))
        
        total_exp = sum(self.expense_area_ids.mapped('amount')) - self.expense_paid
        wizard = self.env['external.expenses.payment.wizard'].create({
            'payment_amount': total_exp,
            'cost_analysis_id': self.id,
            'expense_line_ids': [(6, 0, self.expense_area_ids.ids)],
        })
        return {
            'name': _('Expense Payment'),
            'type': 'ir.actions.act_window',
            'res_model': 'external.expenses.payment.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new'
        }

    def create_po_button(self):
        if not self.partner_id:
            raise ValidationError("Vendor is required.")

        po_vals = {
            'partner_id': self.partner_id.id,
            'company_id': self.env.company.id,
            'lc_id': self.id,
        }

        purchase_id = self.env['purchase.order'].create(po_vals)
        self.purchase_order_id = purchase_id.id
        self.status = 'po'
        
        total_amount = sum(self.bank_loan_ids.mapped('loan_amount')) + self.local_agent_payment_converted + self.total_expense
        exchange_rate = total_amount / self.lc_value if self.lc_value else 0

        for line in self.product_list_ids:
            unit_price_total = (line.price_global * exchange_rate) / line.quantity if line.quantity else 0
            
            po_line_vals = {
                'order_id': purchase_id.id,
                'product_id': line.product_id.id,
                'name': line.product_id.name,
                'product_qty': line.quantity,
                'product_uom': line.uom.id,
                'price_unit': unit_price_total,
                'date_planned': fields.Date.today(),
            }
            
            po_line_id = self.env['purchase.order.line'].create(po_line_vals)
            po_line_id.product_id.standard_price = po_line_id.price_unit

        # Create document history
        self.create_document_history(
            subject=f"Purchase Order Created - {purchase_id.name}",
            related_model='purchase.order',
            related_doc_id=purchase_id.name
        )

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.order',
            'view_mode': 'form',
            'res_id': purchase_id.id,
        }

    def calculate_unit_price_button(self):
        product_list_transient_model = self.env['product.list.transient']
        product_list_transient_model.search([]).unlink()
        
        total_amount = sum(self.bank_loan_ids.mapped('advance_amount')) + sum(self.bank_loan_ids.mapped('due_amount')) + self.total_expense
        exchange_rate = total_amount / self.lc_value if self.lc_value else 0
        
        for line in self.product_list_ids:
            unit_price_total = (line.price_global * exchange_rate) / line.quantity if line.quantity else 0
            product_line = {
                'product_id': line.product_id.id,
                'uom': line.uom.id,
                'unit_price': line.unit_price,
                'quantity': line.quantity,
                'price_global': line.price_global,
                'external_expense': (line.price_global / self.lc_value) * self.total_expense if self.lc_value else 0,
                'unit_price_total': unit_price_total,
            }
            product_list_transient_model.create(product_line)

        return {
            'type': 'ir.actions.act_window',
            'name': _('Calculate Unit Price'),
            'res_model': 'calculate.unit.price',
            'view_mode': 'form',
            'target': 'new',
        }

    def open_advance_wizard(self):
        wizard = self.env['bank.loan.wizard'].create({
            'loan_amount': self.lc_value_converted,
            'advance_amount': self.advance_amount - self.advance_paid,
            'due_amount': self.lc_value_converted - self.advance_amount,
            'bank_name': self.bank_name,
            'branch_name': self.branch_name,
            'ac_no': self.ac_no,
            'lc_number': self.lc_number,
            'lc_id': self.id
        })
        return {
            'name': _('Bank Loan Advance Payment'),
            'type': 'ir.actions.act_window',
            'res_model': 'bank.loan.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new'
        }

    def open_local_payment_wizard(self):
        wizard = self.env['bank.loan.wizard'].create({
            'payment_amount': self.local_agent_payment_converted - self.local_agent_paid,
            'lc_id': self.id
        })
        return {
            'name': _('Local Agent Payment'),
            'type': 'ir.actions.act_window',
            'res_model': 'bank.loan.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new'
        }

    def update_bank_loan_info(self):
        wizard = self.env['bank.loan.wizard'].create({
            'lc_id': self.id
        })
        return {
            'name': _('Update Bank Loan'),
            'type': 'ir.actions.act_window',
            'res_model': 'bank.loan.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new'
        }
        
    def action_add_document_line(self):
        """Add a new document history line"""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Add Document Line',
            'res_model': 'document.history',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_cost_analysis_id': self.id,
                'default_author': self.env.user.id,
            }
        }

    def action_import_documents(self):
        """Import related documents"""
        # Implementation for document import
        self.create_document_history(subject="Documents Imported")
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('Documents imported successfully'),
                'type': 'success',
            }
        }

    def create_document_history(self, subject, related_model=None, related_doc_id=None):
        """Helper method to create document history"""
        self.ensure_one()
        return self.env['document.history'].create({
            'cost_analysis_id': self.id,
            'subject': subject,
            'author': self.env.user.id,
            'related_document_model': related_model,
            'related_document_id': related_doc_id,
        })

@api.model
def create(self, vals_list):
    """
    Create new records with automatic sequence generation
    """
    # Handle both single dictionary and list of dictionaries
    if isinstance(vals_list, dict):
        vals_list = [vals_list]
    
    records = self
    for vals in vals_list:
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('cost.analysis') or 'New'
        
        # Create record and store for history creation
        record = super(CostAnalysis, records).create([vals])
        records += record
        
        # Create initial document history
        record.create_document_history(subject="LC Created")
    
    return records

class DocumentHistory(models.Model):
    _name = 'document.history'
    _description = 'Document History'
    _order = 'date desc'
    
    date = fields.Date(string="Date", default=fields.Date.today, required=True)
    subject = fields.Char(string="Subject", required=True)
    author = fields.Many2one('res.users', string="Author", default=lambda self: self.env.user, required=True)
    related_document_model = fields.Char(string="Related Document Model")
    related_document_id = fields.Char(string="Related Document ID")
    cost_analysis_id = fields.Many2one('cost.analysis', string="Cost Analysis", required=True)

    def save(self):
        """Save method for the form"""
        return {'type': 'ir.actions.act_window_close'}

class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    @api.model
    def _prepare_purchase_order_line(self, product_id, product_qty, product_uom, company_id, partner, order, **kwargs):
        seller = product_id._select_seller(
            partner_id=partner,
            quantity=product_qty,
            date=order.date_order and order.date_order.date(),
            uom_id=product_uom
        )
        
        return {
            'order_id': order.id,
            'product_id': product_id.id,
            'product_uom': product_uom.id,
            'product_qty': product_qty,
            'price_unit': seller.price if seller else 0.0,
            'name': product_id.name,
            'date_planned': order.date_planned or fields.Datetime.now(),
        }