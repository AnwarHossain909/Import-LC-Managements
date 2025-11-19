from odoo import models, fields, api, _
from odoo.exceptions import UserError

class BankLoan(models.Model):
    _name = "bank.loan"
    _description = "Bank Loan for Cost Analysis"
    _rec_name = "lc_number"

    loan_amount = fields.Float(string="Total Amount")
    advance_amount = fields.Float(string="Advance Ammount")
    due_amount = fields.Float(string="Due Amount")
    paid_amount = fields.Float(string="Paid Amount")
    interest = fields.Float(string="Interest")
    date_issued = fields.Date(string="Date Issued")
    due_date = fields.Date(string="Due Date")
    bank_name = fields.Char(string="Bank Name")
    branch_name = fields.Char(string="Branch Name")  
    ac_no = fields.Char(string="A/C No")
    lc_number = fields.Char(string="LC Number")
    lc_id = fields.Many2one("cost.analysis",string="LC")
    payment_journal_id = fields.Many2one("account.journal",string="Payment Journal")
    journal_entries_ids = fields.Many2many("account.move","account_move_bank_loan",string="Journal Entries")
    loan_paid = fields.Boolean("Loan Paid")

    def action_register_payment(self):
        return {
                'name': _('Bank Loan Payment'),
                'type': 'ir.actions.act_window',
                'res_model': 'bank.loan.wizard',
                'view_mode': 'form',
                'view_id': self.env.ref('ov_cost_analysis.view_bank_loan_payment_wizard_form').id,
                'target': 'new',
                'context':{
                        'default_payment_amount': self.due_amount,
                        'default_lc_id': self.lc_id.id,
                    }
            }


class BankLoanWizard(models.TransientModel):
    _name = "bank.loan.wizard"
    _description = "Bank Loan Wizard for Cost Analysis"

    loan_amount = fields.Float(string="Loan Amount")
    advance_amount = fields.Float(string="Advance Amount")
    additional_amount = fields.Float(string="Additional Extra Amount")
    advance_amount_local = fields.Float(string="Local Advance Amount")
    margin = fields.Float(string="Margin")
    exchange_rate = fields.Float(string="Bank Exchange Rate")
    exchange_rate_local = fields.Float(string="Local Exchange Rate")
    due_amount = fields.Float(string="Due Amount")
    paid_amount = fields.Float(string="Paid Amount")
    payment_amount = fields.Float(string="Payment Amount")
    interest = fields.Float(string="Interest")
    date_issued = fields.Date(string="Date Issued")
    date = fields.Date(string="Date", default=lambda self: fields.Date.today())
    due_date = fields.Date(string="Due Date")
    bank_name = fields.Char(string="Bank Name")
    branch_name = fields.Char(string="Branch Name")  
    ac_no = fields.Char(string="A/C No")
    lc_number = fields.Char(string="LC Number")
    lc_id = fields.Many2one("cost.analysis", string="LC")
    payment_journal_id = fields.Many2one("account.journal", string="Bank Payment Journal", domain="[('type','in',('bank','cash'))]")
    payment_journal_id_local = fields.Many2one("account.journal", string="Local Payment Journal", domain="[('type','in',('bank','cash'))]")
    total_loan_amount = fields.Float(string="Total Loan Amount")
    add_interest = fields.Boolean(string="Add Interest")
    is_paid_or_loan = fields.Selection(
        selection=[('loan','Keep as Loan'),('paid',"Pay as Instantly")], 
        default="loan", 
        string="Loan or Paid?"
    )
    reference = fields.Char(string="Bank Reference")
    reference_local = fields.Char(string="Local Reference")


    def confirm_additional_charges(self):
        exchange_rate = 0
        if self.loan_amount:
            exchange_rate = self.loan_amount / self.lc_id.lc_value
            self.lc_id.exchange_rate = exchange_rate
            self.lc_id.lc_value_converted = self.loan_amount
            self.lc_id.bank_loan_ids.loan_amount = self.lc_id.lc_value_converted
            
        if self.advance_amount or self.additional_amount:
            margin_advance = self.lc_id.margin_amount + self.advance_amount
            margin = (margin_advance / self.lc_id.lc_value_converted)
            self.lc_id.margin_rate = margin
            self.lc_id.margin_amount = margin_advance
            self.lc_id.other_lc_expense = self.lc_id.other_lc_expense + self.additional_amount
            self.lc_id.advance_amount = self.lc_id.margin_amount + self.lc_id.other_lc_expense

            advance_account_id = self.env.user.company_id.advance_account_id
            journal_entry= self.env['account.move'].create({
                'name': '/',
                'move_type': 'entry',
                'ref': self.reference,
                'date': self.date,
                'lc_id': self.lc_id.id,
                'journal_id': self.payment_journal_id.id,
                'line_ids': [(0, 0, {
                            'name': "Bank Loan Advance",
                            'credit': self.advance_amount + self.additional_amount,
                            'account_id': self.payment_journal_id.default_account_id.id,
                            'date': self.date,
                        }), (0, 0, {
                            'name': "Bank Loan Advance",
                            'debit': self.advance_amount + self.additional_amount,
                            'account_id': advance_account_id.id,
                            'date': self.date,
                        })]
            })
            journal_entry.action_post()
            self.lc_id.journal_ids = [(4,journal_entry.id)]
            self.lc_id.advance_paid = self.lc_id.advance_paid + self.advance_amount + self.additional_amount
            self.lc_id.is_advance_paid = True

            
            self.lc_id.bank_loan_ids.paid_amount = self.lc_id.advance_paid
            self.lc_id.bank_loan_ids.due_amount = self.lc_id.lc_value_converted - self.lc_id.advance_paid

        if self.advance_amount_local:
            local_advance = self.lc_id.local_agent_payment_converted + self.advance_amount_local
            local_exchange_rate = (local_advance / self.lc_id.local_agent_payment) * 100.00

            self.lc_id.local_conversion_rate = local_exchange_rate
            self.lc_id.local_agent_payment_converted = local_advance

            advance_account_id = self.env.user.company_id.advance_account_id
            journal_entry= self.env['account.move'].create({
                'name': '/',
                'move_type': 'entry',
                'ref': self.reference,
                'date': self.date,
                'lc_id': self.lc_id.id,
                'journal_id': self.payment_journal_id.id,
                'line_ids': [(0, 0, {
                            'name': "Local Advance",
                            'credit': self.advance_amount_local,
                            'account_id': self.payment_journal_id.default_account_id.id,
                            'date': self.date,
                        }), (0, 0, {
                            'name': "Local Advance",
                            'debit': self.advance_amount_local,
                            'account_id': advance_account_id.id,
                            'date': self.date,
                        })]
            })
            journal_entry.action_post()
            self.lc_id.journal_ids = [(4,journal_entry.id)]
            self.lc_id.local_agent_paid = self.lc_id.local_agent_paid + self.advance_amount_local
        pass

    def create_bank_loan_from_wiz(self):
        if self:
            advance_account_id = self.env.user.company_id.advance_account_id
            journal_entry= self.env['account.move'].create({
                'name': '/',
                'move_type': 'entry',
                'ref': self.reference,
                'date': self.date,
                'lc_id': self.lc_id.id,
                'journal_id': self.payment_journal_id.id,
                'line_ids': [(0, 0, {
                            'name': "Bank Loan Advance",
                            'credit': self.advance_amount,
                            'account_id': self.payment_journal_id.default_account_id.id,
                            'date': self.date,
                        }), (0, 0, {
                            'name': "Bank Loan Advance",
                            'debit': self.advance_amount,
                            'account_id': advance_account_id.id,
                            'date': self.date,
                        })]
            })
            journal_entry.action_post()
            self.lc_id.journal_ids = [(4,journal_entry.id)]
            self.lc_id.advance_paid = self.lc_id.advance_paid + self.advance_amount
            if self.lc_id.advance_paid >= self.lc_id.advance_amount:
                self.lc_id.is_advance_paid = True

            if not self.lc_id.is_loan_created:
                self.lc_id.is_loan_created = True
                loan_view = self.env['bank.loan'].create({
                    'loan_amount': self.loan_amount,
                    'advance_amount':self.advance_amount,
                    'due_amount':self.loan_amount-self.advance_amount,
                    'paid_amount':self.advance_amount,
                    'interest':self.interest,
                    'date_issued':self.date_issued,
                    'due_date':self.due_date,
                    'bank_name':self.bank_name,
                    'branch_name':self.branch_name,
                    'ac_no':self.ac_no,
                    'lc_number':self.lc_number,
                    'lc_id':self.lc_id.id,
                    'payment_journal_id':self.payment_journal_id.id,
                    'journal_entries_ids': [(4,journal_entry.id)]
                })
            
            else:
                self.lc_id.bank_loan_ids.write({
                    "paid_amount":  self.lc_id.bank_loan_ids.paid_amount + self.advance_amount
                })

            
        else:
            raise UserError(_("No Self Found"))
    
    def post_local_agent_payment(self):
        if self:
            advance_account_id = self.env.user.company_id.advance_account_id
            journal_entry= self.env['account.move'].create({
                'name': '/',
                'move_type': 'entry',
                'ref': self.reference,
                'date': self.date,
                'lc_id': self.lc_id.id,
                'journal_id': self.payment_journal_id.id,
                'line_ids': [(0, 0, {
                            'name': "Local Agent Payment",
                            'credit': self.payment_amount,
                            'account_id': self.payment_journal_id.default_account_id.id,
                            'date': self.date,
                        }), (0, 0, {
                            'name': "Local Agent Payment",
                            'debit': self.payment_amount,
                            'account_id': advance_account_id.id,
                            'date': self.date,
                        })]
            })
            journal_entry.action_post()
            self.lc_id.journal_ids = [(4,journal_entry.id)]
            self.lc_id.local_agent_paid = self.lc_id.local_agent_paid + self.payment_amount
            if self.lc_id.local_agent_paid >= self.lc_id.local_agent_payment_converted:
                self.lc_id.is_local_payment_done = True
        else:
            raise UserError(_("No Self Found"))
        pass
    
    def validate_bank_loan_from_wiz(self):
        self.lc_id.status = 'posted'
        self.lc_id.validation_date = fields.Date.today()
        
        loan_account_id = self.env.user.company_id.loan_account_id
        loan_payable_account_id = self.env.user.company_id.loan_payable_account_id
        cost_journal_id = self.env.user.company_id.cost_journal_id

        if self.is_paid_or_loan == 'loan':
            self.lc_id.bank_loan_ids.due_amount = self.loan_amount
            total_amount = self.loan_amount + self.lc_id.bank_loan_ids.advance_amount
            self.lc_id.bank_loan_ids.loan_amount = total_amount
            journal_entry= self.env['account.move'].create({
                'name': '/',
                'move_type': 'entry',
                'ref': self.reference,
                'lc_id': self.lc_id.id,
                'date': self.date,
                'partner_id': self.lc_id.bank_partner_id.id,
                'journal_id': cost_journal_id.id,
                'line_ids': [(0, 0, {
                            'name': "Bank Payable",
                            'debit': self.loan_amount,
                            'partner_id': self.lc_id.bank_partner_id.id,
                            'account_id': loan_account_id.id,
                            'date': self.date,
                        }), (0, 0, {
                            'name': "Bank Payable",
                            'credit': self.loan_amount,
                            'partner_id': self.lc_id.bank_partner_id.id,
                            'account_id': loan_payable_account_id.id,
                            'date': self.date,
                        })]
            })
            journal_entry.action_post()
            self.lc_id.journal_ids = [(4,journal_entry.id)]
        elif self.is_paid_or_loan == 'paid':
            self.lc_id.bank_loan_ids.due_amount = 0
            total_amount = self.loan_amount + self.lc_id.bank_loan_ids.advance_amount
            self.lc_id.bank_loan_ids.loan_amount = total_amount
            self.lc_id.bank_loan_ids.paid_amount = total_amount

            journal_entry= self.env['account.move'].create({
                'name': '/',
                'move_type': 'entry',
                'ref': self.reference,
                'lc_id': self.lc_id.id,
                'date': self.date,
                'partner_id': self.lc_id.bank_partner_id.id,
                'journal_id': self.payment_journal_id.id,
                'line_ids': [(0, 0, {
                            'name': "Bank Due Payment",
                            'debit': self.loan_amount,
                            'partner_id': self.lc_id.bank_partner_id.id,
                            'account_id': loan_account_id.id,
                            'date': self.date,
                        }), (0, 0, {
                            'name': "Bank Due Payment",
                            'credit': self.loan_amount,
                            'partner_id': self.lc_id.bank_partner_id.id,
                            'account_id': self.payment_journal_id.default_account_id.id,
                            'date': self.date,
                        })]
            })
            journal_entry.action_post()
            self.lc_id.journal_ids = [(4,journal_entry.id)]
        pass

    def adjust_bank_loan_from_wiz(self):
        
        total_amount = self.loan_amount + self.lc_id.bank_loan_ids.advance_amount
        self.lc_id.bank_loan_ids.loan_amount = total_amount
        self.lc_id.bank_loan_ids.due_amount = self.loan_amount
        if self.loan_amount > self.total_loan_amount:
            loan_expense_adjust_account_id = self.env.user.company_id.loan_expense_adjust_account_id
            loan_payable_account_id = self.env.user.company_id.loan_payable_account_id
            cost_journal_id = self.env.user.company_id.cost_journal_id
            extra_amount = self.loan_amount - self.total_loan_amount
            journal_entry= self.env['account.move'].create({
                'name': '/',
                'move_type': 'entry',
                'ref': self.lc_number,
                'lc_id': self.lc_id.id,
                'date': self.date,
                'partner_id': self.lc_id.bank_partner_id.id,
                'journal_id': cost_journal_id.id,
                'line_ids': [(0, 0, {
                            'name': "Bank loan Expense",
                            'debit': extra_amount,
                            'partner_id': self.lc_id.bank_partner_id.id,
                            'account_id': loan_expense_adjust_account_id.id,
                            'date': self.date,
                        }), (0, 0, {
                            'name': "Extra amount bank loan",
                            'credit': extra_amount,
                            'partner_id': self.lc_id.bank_partner_id.id,
                            'account_id': loan_payable_account_id.id,
                            'date': self.date,
                        })]
            })
            journal_entry.action_post()
            self.lc_id.journal_ids = [(4,journal_entry.id)]
        if self.loan_amount < self.total_loan_amount:
            loan_income_adjust_account_id = self.env.user.company_id.loan_income_adjust_account_id
            loan_payable_account_id = self.env.user.company_id.loan_payable_account_id
            cost_journal_id = self.env.user.company_id.cost_journal_id
            extra_amount = self.total_loan_amount - self.loan_amount 
            journal_entry= self.env['account.move'].create({
                'name': '/',
                'move_type': 'entry',
                'ref': self.lc_number,
                'lc_id': self.lc_id.id,
                'partner_id': self.lc_id.bank_partner_id.id,
                'journal_id': cost_journal_id.id,
                'date': self.date,
                'line_ids': [(0, 0, {
                            'name': "Bank loan Reduce",
                            'debit': extra_amount,
                            'partner_id': self.lc_id.bank_partner_id.id,
                            'account_id': loan_payable_account_id.id,
                            'date': self.date,
                        }), (0, 0, {
                            'name': "Extra amount bank loan",
                            'credit': extra_amount,
                            'partner_id': self.lc_id.bank_partner_id.id,
                            'account_id': loan_income_adjust_account_id.id,
                            'date': self.date,
                        })]
            })
            journal_entry.action_post()
            self.lc_id.journal_ids = [(4,journal_entry.id)]
            pass
    
    def action_make_loan_payment(self):
        payment_acount_id = self.payment_journal_id.default_account_id
        loan_payable_account_id = self.env.user.company_id.loan_payable_account_id
        payment_journal_id = self.payment_journal_id
        total_payment_amount = self.payment_amount + self.interest

        journal_entry= self.env['account.move'].create({
            'name': '/',
            'move_type': 'entry',
            'ref': self.reference,
            'lc_id': self.lc_id.id,
            'date': self.date,
            'partner_id': self.lc_id.bank_partner_id.id,
            'journal_id': payment_journal_id.id,
            'line_ids': [(0, 0, {
                        'name': "Loan Payment",
                        'debit': total_payment_amount,
                        'partner_id': self.lc_id.bank_partner_id.id,
                        'account_id': loan_payable_account_id.id,
                        'date': self.date,
                    }), (0, 0, {
                        'name': "Loan Payment",
                        'credit': total_payment_amount,
                        'partner_id': self.lc_id.bank_partner_id.id,
                        'account_id': payment_acount_id.id,
                        'date': self.date,
                    })]
        })
        journal_entry.action_post()
        self.lc_id.journal_ids = [(4,journal_entry.id)]
        self.lc_id.bank_loan_ids.due_amount = self.lc_id.bank_loan_ids.due_amount - self.payment_amount
        self.lc_id.bank_loan_ids.paid_amount = self.lc_id.bank_loan_ids.paid_amount + self.payment_amount + self.interest
        if self.lc_id.bank_loan_ids.due_amount <= 0:
            self.lc_id.bank_loan_ids.loan_paid = True
        
        if self.add_interest:
            loan_expense_adjust_account_id = self.env.user.company_id.loan_expense_adjust_account_id
            loan_payable_account_id = self.env.user.company_id.loan_payable_account_id
            cost_journal_id = self.env.user.company_id.cost_journal_id
            extra_amount = self.interest
            journal_entry= self.env['account.move'].create({
                'name': '/',
                'move_type': 'entry',
                'ref': self.reference,
                'lc_id': self.lc_id.id,
                'date': self.date,
                'partner_id': self.lc_id.bank_partner_id.id,
                'journal_id': cost_journal_id.id,
                'line_ids': [(0, 0, {
                            'name': "Bank loan Interest as Expense",
                            'debit': extra_amount,
                            'partner_id': self.lc_id.bank_partner_id.id,
                            'account_id': loan_expense_adjust_account_id.id,
                            'date': self.date,
                        }), (0, 0, {
                            'name': "Bank loan Interest as Expense",
                            'credit': extra_amount,
                            'partner_id': self.lc_id.bank_partner_id.id,
                            'account_id': loan_payable_account_id.id,
                            'date': self.date,
                        })]
            })
            journal_entry.action_post()
            self.lc_id.journal_ids = [(4,journal_entry.id)]
        pass
