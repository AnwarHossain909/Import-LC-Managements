from odoo import models, fields, api, _

class ExternalExpenses(models.Model):
    _name = "external.expenses"
    _description = "External Expenses"
    _rec_name = 'expense_area_id'

    cost_analysis_id = fields.Many2one('cost.analysis',string="Cost Analysis")
    expense_area_id = fields.Many2one('lc.expense.area',string="Expense Area")
    details = fields.Char(string="Details")
    product_id = fields.Many2one('product.product',string="Product")
    amount = fields.Float(string="Amount",digits=(12, 3))
    status = fields.Selection([('posted', 'Posted'), ('draft', 'Draft')],string="Status",default="draft")

    def post_button(self):
        pass




class ExternalExpensesPayment(models.TransientModel):
    _name = "external.expenses.payment.wizard"
    _description = "External Expenses Payment Wizard"


    payment_journal_id = fields.Many2one("account.journal",string=("Payment Journal"),domain="[('type','in',('bank','cash'))]")
    payment_amount = fields.Float("Payment Amount")
    cost_analysis_id = fields.Many2one("cost.analysis", string="LC")
    expense_line_ids = fields.Many2many("external.expenses", string="Expenses")
    date = fields.Date(string="Date", default=lambda self: fields.Date.today())
    reference = fields.Char("Reference")

    def post_expense_entries(self):
        expense_account_id = self.env.user.company_id.cost_account_id
        line_values = list()
        line_values.append((0, 0, {
                        'name': "Payment",
                        'credit': self.payment_amount,
                        'date': self.date,
                        'account_id': self.payment_journal_id.default_account_id.id,
                    }))
        line_values.append((0, 0, {
                        'name': "Expense",
                        'debit': self.payment_amount,
                        'date': self.date,
                        'account_id': expense_account_id.id,
                    }))
        # for line in self.expense_line_ids:
        #     line_values.append((0, 0, {
        #                 'name': "Expense Area - " + line.expense_area_id.name,
        #                 'debit': line.amount,
        #                 'account_id': expense_account_id.id,
        #                 'date': self.date,
        #             }))
        #     line.status = 'posted'
        journal_entry= self.env['account.move'].create({
            'name': '/',
            'move_type': 'entry',
            'date': self.date,
            'ref': self.reference,
            'lc_id': self.cost_analysis_id.id,
            'journal_id': self.payment_journal_id.id,
            'line_ids': line_values
        })
        journal_entry.action_post()
        self.cost_analysis_id.journal_ids = [(4,journal_entry.id)]
        self.cost_analysis_id.expense_paid = self.cost_analysis_id.expense_paid + self.payment_amount
        if self.cost_analysis_id.expense_paid == self.cost_analysis_id.total_expense:
            self.cost_analysis_id.is_expense_paid = True
            for line in self.expense_line_ids:
                line.status = 'posted'
        pass
