from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    lc_id = fields.Many2one("cost.analysis", string="LC")

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    exclude_from_invoice_tab = fields.Boolean(string='Exclude from Invoice/Bill Tab')


class AccountMove(models.Model):
    _inherit = 'account.move'

    lc_id = fields.Many2one("cost.analysis", string="LC")


    # def action_post(self):
    #     purchase_order = self.line_ids.mapped('purchase_order_id')
    #     if len(purchase_order)>0 and purchase_order[0].lc_id:
    #         lc_id = purchase_order[0].lc_id
    #         credit_amount = 0
    #         for line in self.line_ids:
    #             if line.account_id.account_type == 'Payable':
    #                 credit_amount = line.credit
    #                 line.with_context(check_move_validity=False).write({'credit':0.0})
            
    #         self.env['account.move.line'].with_context(check_move_validity=False).create({
    #                     'name': "LC-Advance",
    #                     'move_id': self.id,
    #                     'debit': 0.0,
    #                     'credit': lc_id.bank_loan_ids.advance_amount,
    #                     'account_id': self.env.user.company_id.advance_account_id.id,
    #                     'exclude_from_invoice_tab': True,
    #                 })
            
    #         self.env['account.move.line'].with_context(check_move_validity=False).create({
    #                     'name': "LC-Expenses",
    #                     'move_id': self.id,
    #                     'debit': 0.0,
    #                     'credit': lc_id.total_expense,
    #                     'account_id': self.env.user.company_id.cost_account_id.id,
    #                     'exclude_from_invoice_tab': True,
    #                 })
            
    #         self.env['account.move.line'].with_context(check_move_validity=False).create({
    #                     'name': "LC-Payment-to-Local-Agent",
    #                     'move_id': self.id,
    #                     'debit': 0.0,
    #                     'credit': lc_id.local_agent_payment_converted,
    #                     'account_id': self.env.user.company_id.advance_account_id.id,
    #                     'exclude_from_invoice_tab': True,
    #                 })
            
    #         self.env['account.move.line'].with_context(check_move_validity=False).create({
    #                     'name': "LC-Loan",
    #                     'move_id': self.id,
    #                     'debit': 0.0,
    #                     'credit': (lc_id.bank_loan_ids.loan_amount - lc_id.bank_loan_ids.advance_amount)  + (credit_amount-lc_id.bank_loan_ids.advance_amount - lc_id.local_agent_payment_converted - lc_id.total_expense-lc_id.bank_loan_ids.due_amount),
    #                     'account_id': self.env.user.company_id.loan_account_id.id,
    #                     'exclude_from_invoice_tab': True,
    #                 })
    #     result = super(AccountMove, self).action_post()
    #     return result

    # def action_post(self):
    #     purchase_order = self.line_ids.mapped('purchase_order_id')
    #     total_credit = 0  
    #     if purchase_order and purchase_order[0].lc_id:
    #         lc_id = purchase_order[0].lc_id
    #         credit_amount = 0

    #         # Update payable lines by setting credit to 0
    #         for line in self.line_ids:
    #             if line.account_id.account_type == 'liability_payable':  
    #                 credit_amount = line.credit
    #                 line.with_context(check_move_validity=False).write({'credit': 0.0})

    #         # LC Advance Entry
    #         lc_advance_amount = lc_id.bank_loan_ids.advance_amount
    #         total_credit += lc_advance_amount
    #         self.env['account.move.line'].with_context(check_move_validity=False).create({
    #             'name': "LC-Advance",
    #             'move_id': self.id,
    #             'debit': 0.0,
    #             'credit': lc_advance_amount,
    #             'account_id': self.env.user.company_id.advance_account_id.id,
    #         })

    #         # LC Expenses Entry
    #         lc_expense_amount = lc_id.total_expense
    #         total_credit += lc_expense_amount
    #         self.env['account.move.line'].with_context(check_move_validity=False).create({
    #             'name': "LC-Expenses",
    #             'move_id': self.id,
    #             'debit': 0.0,
    #             'credit': lc_expense_amount,
    #             'account_id': self.env.user.company_id.cost_account_id.id,
    #         })

    #         # LC Payment to Local Agent Entry
    #         local_agent_payment = lc_id.local_agent_payment_converted
    #         total_credit += local_agent_payment
    #         self.env['account.move.line'].with_context(check_move_validity=False).create({
    #             'name': "LC-Payment-to-Local-Agent",
    #             'move_id': self.id,
    #             'debit': 0.0,
    #             'credit': local_agent_payment,
    #             'account_id': self.env.user.company_id.advance_account_id.id,
    #         })

    #         # LC Loan Entry
    #         remaining_credit = (
    #             lc_id.bank_loan_ids.loan_amount - lc_id.bank_loan_ids.advance_amount +
    #             (credit_amount - lc_id.bank_loan_ids.advance_amount - lc_id.local_agent_payment_converted - lc_id.total_expense - lc_id.bank_loan_ids.due_amount)
    #         )
    #         total_credit += remaining_credit
    #         self.env['account.move.line'].with_context(check_move_validity=False).create({
    #             'name': "LC-Loan",
    #             'move_id': self.id,
    #             'debit': 0.0,
    #             'credit': remaining_credit,
    #             'account_id': self.env.user.company_id.loan_account_id.id,
    #         })

    #     result = super(AccountMove, self).action_post()
    #     return result   


    def action_post(self):
        for move in self:
            purchase_order = move.line_ids.mapped('purchase_order_id')
            if purchase_order and purchase_order[0].lc_id:
                lc_id = purchase_order[0].lc_id
                credit_amount = 0
                for line in move.line_ids:
                    if line.account_id.account_type == 'liability_payable': 
                        credit_amount = line.credit
                        line.with_context(check_move_validity=False).write({'credit': 0.0})

                self.env['account.move.line'].with_context(check_move_validity=False).create({
                    'name': "LC-Advance",
                    'move_id': move.id,
                    'debit': 0.0,
                    'credit': lc_id.bank_loan_ids.advance_amount,
                    'account_id': self.env.user.company_id.advance_account_id.id,
                    'exclude_from_invoice_tab': True,
                })

                self.env['account.move.line'].with_context(check_move_validity=False).create({
                    'name': "LC-Expenses",
                    'move_id': move.id,
                    'debit': 0.0,
                    'credit': lc_id.total_expense,
                    'account_id': self.env.user.company_id.cost_account_id.id,
                    'exclude_from_invoice_tab': True,
                })

                self.env['account.move.line'].with_context(check_move_validity=False).create({
                    'name': "LC-Payment-to-Local-Agent",
                    'move_id': move.id,
                    'debit': 0.0,
                    'credit': lc_id.local_agent_payment_converted,
                    'account_id': self.env.user.company_id.advance_account_id.id,
                    'exclude_from_invoice_tab': True,
                })

                remaining_credit = (lc_id.bank_loan_ids.loan_amount - lc_id.bank_loan_ids.advance_amount) + \
                                   (credit_amount - lc_id.bank_loan_ids.advance_amount - lc_id.local_agent_payment_converted - lc_id.total_expense - lc_id.bank_loan_ids.due_amount)

                self.env['account.move.line'].with_context(check_move_validity=False).create({
                    'name': "LC-Loan",
                    'move_id': move.id,
                    'debit': 0.0,
                    'credit': remaining_credit,
                    'account_id': self.env.user.company_id.loan_account_id.id,
                    'exclude_from_invoice_tab': True,
                })
                
            elif move.lc_id and move.lc_id.all_valivatde_created:
                lc_id = move.lc_id
                credit_amount = 0

                for line in move.line_ids:
                    if line.account_id.account_type == 'liability_payable': 
                        credit_amount = line.credit
                        line.with_context(check_move_validity=False).write({'credit': 0.0})

                self.env['account.move.line'].with_context(check_move_validity=False).create({
                    'name': "LC-Advance",
                    'move_id': move.id,
                    'debit': 0.0,
                    'credit': lc_id.bank_loan_ids.advance_amount,
                    'account_id': self.env.user.company_id.advance_account_id.id,
                    'exclude_from_invoice_tab': True,
                })

                self.env['account.move.line'].with_context(check_move_validity=False).create({
                    'name': "LC-Expenses",
                    'move_id': move.id,
                    'debit': 0.0,
                    'credit': lc_id.total_expense,
                    'account_id': self.env.user.company_id.cost_account_id.id,
                    'exclude_from_invoice_tab': True,
                })

                self.env['account.move.line'].with_context(check_move_validity=False).create({
                    'name': "LC-Payment-to-Local-Agent",
                    'move_id': move.id,
                    'debit': 0.0,
                    'credit': lc_id.local_agent_payment_converted,
                    'account_id': self.env.user.company_id.advance_account_id.id,
                    'exclude_from_invoice_tab': True,
                })

                remaining_credit = (lc_id.bank_loan_ids.loan_amount - lc_id.bank_loan_ids.advance_amount) + \
                                   (credit_amount - lc_id.bank_loan_ids.advance_amount - lc_id.local_agent_payment_converted - lc_id.total_expense - lc_id.bank_loan_ids.due_amount)

                self.env['account.move.line'].with_context(check_move_validity=False).create({
                    'name': "LC-Loan",
                    'move_id': move.id,
                    'debit': 0.0,
                    'credit': remaining_credit,
                    'account_id': self.env.user.company_id.loan_account_id.id,
                    'exclude_from_invoice_tab': True,
                })


        result = super(AccountMove, self).action_post()
        return result


  