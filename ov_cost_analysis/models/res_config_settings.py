from odoo import models, fields, api
from odoo.exceptions import UserError

# Res Company Model - Temporary fix
class ResCompany(models.Model):
    _inherit = 'res.company'

    cost_journal_id = fields.Many2one("account.journal", string="LC Loan Journal")
    cost_account_id = fields.Many2one("account.account", string="LC Expense Account")
    loan_account_id = fields.Many2one("account.account", string="LC Loan Account")
    loan_payable_account_id = fields.Many2one("account.account", string="LC Loan Payable Account")
    loan_income_adjust_account_id = fields.Many2one("account.account", string="LC Loan Income Adjust Account")
    loan_expense_adjust_account_id = fields.Many2one("account.account", string="LC Loan Expense Adjust Account")
    advance_account_id = fields.Many2one("account.account", string="LC Advance Account")


# Res Config Settings Model - Temporary fix
class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    cost_journal_id = fields.Many2one(related="company_id.cost_journal_id", string="LC Loan Journal", readonly=False)
    cost_account_id = fields.Many2one(related="company_id.cost_account_id", string="LC Expense Account", readonly=False)
    loan_account_id = fields.Many2one(related="company_id.loan_account_id", string="LC Loan Account", readonly=False)
    loan_payable_account_id = fields.Many2one(related="company_id.loan_payable_account_id", string="LC Payable Account", readonly=False)
    loan_income_adjust_account_id = fields.Many2one(related="company_id.loan_income_adjust_account_id", string="LC Loan Income Adjust Account", readonly=False)
    loan_expense_adjust_account_id = fields.Many2one(related="company_id.loan_expense_adjust_account_id", string="LC Loan Expense Adjust Account", readonly=False)
    advance_account_id = fields.Many2one(related="company_id.advance_account_id", string="LC Advance Account", readonly=False)