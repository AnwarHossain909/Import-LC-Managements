# -*- encoding: utf-8 -*-

import logging
import babel
import base64
import copy
import datetime
import dateutil.relativedelta as relativedelta

import functools
import lxml
from werkzeug import urls
from odoo.exceptions import UserError, ValidationError
from odoo import _, api, fields, models, tools
from odoo.tools import pycompat
from odoo.tools.safe_eval import safe_eval

_logger = logging.getLogger(__name__)

try:
    from jinja2.sandbox import SandboxedEnvironment
    mako_template_env = SandboxedEnvironment(
        block_start_string="<%",
        block_end_string="%>",
        variable_start_string="${",
        variable_end_string="}",
        comment_start_string="<%doc>",
        comment_end_string="</%doc>",
        line_statement_prefix="%",
        line_comment_prefix="##",
        trim_blocks=True,
        autoescape=True,
    )
    mako_template_env.globals.update({
        'str': str,
        'quote': urls.url_quote,
        'urlencode': urls.url_encode,
        'datetime': datetime,
        'len': len,
        'abs': abs,
        'min': min,
        'max': max,
        'sum': sum,
        'filter': filter,
        'reduce': functools.reduce,
        'map': map,
        'round': round,
        'relativedelta': lambda *a, **kw : relativedelta.relativedelta(*a, **kw),
    })
    mako_safe_template_env = copy.copy(mako_template_env)
    mako_safe_template_env.autoescape = False
except ImportError:
    _logger.warning("jinja2 not available, templating features will not work!")


class LcLetterManagement(models.Model):
    _name = 'lc.letter.management'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'LC Letter Management'

    name = fields.Char(string='Name', required=True, readonly=True, default='/', copy=False)
    partner_id = fields.Many2one('res.partner', string='Vendor', ondelete="restrict", help="Partner to whome certificate asigned")
    user_id = fields.Many2one('res.users', string='Responsible', ondelete="restrict", default=lambda self: self.env.user.id, 
        help="User who provided certificate")
    date = fields.Date(string='Date', default=fields.Date.today)
    certificate_content = fields.Html(string='Certificate Content')
    state = fields.Selection([
        ('draft','Draft'),
        ('done','Done')
    ], string='Status', default="draft") 
    template_id = fields.Many2one('lc.template', string="Lc Template", ondelete="restrict")
    print_header_in_report = fields.Boolean(string="Print Header", default=False)
    ref_no = fields.Char(string='Reference Number')
    company_id = fields.Many2one('res.company', ondelete='restrict', 
        string='Company', default=lambda self: self.env.company.id)
    exclude_header_footer = fields.Boolean(
        string='Exclude Header/Footer',
        default=True,
        help="Check this box if the header and footer should be excluded from the report.",
    )
    
    # method for unique reference number
    @api.constrains('ref_no')
    def _check_unique_ref_no(self):
        for record in self:
            if record.ref_no:
                duplicates = self.search([('ref_no', '=', record.ref_no), ('id', '!=', record.id)])
                if duplicates:
                    raise ValidationError("Reference Number must be unique!")
                
    def action_done(self):
        self.name = self.env['ir.sequence'].next_by_code('lc.letter.management')
        self.state = 'done'
   
    @api.onchange('template_id')
    def onchange_template(self):
        if self.template_id:
            mako_env = mako_safe_template_env
            template = mako_env.from_string(tools.ustr(self.template_id.certificate_content))

            variables = {
                'format_date': lambda date, format=False, context=self._context: self._format_date(date, format),
                'format_tz': lambda dt, tz=False, format=False, context=self._context: self._format_tz(dt, tz, format),
                'format_amount': lambda amount, currency, context=self._context: self._format_amount(amount, currency),
                'user': self.env.user,
                'ctx': self._context,  # context kw would clash with mako internals
            }

            variables['object'] = self
            try:
                certificate_content = template.render(variables)
            except Exception as e:
                certificate_content = _('Please Select Required Fields first and then reselect template to render template properly.')
            self.certificate_content = certificate_content

    def _format_date(self, date, format=False):
        """Helper method to format date"""
        if not date:
            return ""
        if isinstance(date, str):
            date = fields.Date.from_string(date)
        if format:
            return date.strftime(format)
        return fields.Date.to_string(date)

    def _format_tz(self, dt, tz=False, format=False):
        """Helper method to format datetime with timezone"""
        if not dt:
            return ""
        if isinstance(dt, str):
            dt = fields.Datetime.from_string(dt)
        if format:
            return dt.strftime(format)
        return fields.Datetime.to_string(dt)

    def _format_amount(self, amount, currency):
        """Helper method to format amount with currency"""
        if currency:
            return f"{amount:.2f} {currency.name}"
        return f"{amount:.2f}"

    def unlink(self):
        for data in self:
            if data.state in ['done']:
                raise UserError(('You can only delete in draft'))
        return super(LcLetterManagement, self).unlink()


class CertificateTemplate(models.Model):
    _name = 'lc.template'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Certificate Template'

    name = fields.Char(string="Template")
    certificate_content = fields.Html(string='Certificate Content')


class Partner(models.Model):
    _inherit = 'res.partner' 

    def action_open_certificate(self):
        action = self.env["ir.actions.actions"]._for_xml_id("ov_cost_analysis.action_certificate_management")
        action['domain'] = [('partner_id','=',self.id)]
        action['context'] = {'default_partner_id': self.id}
        return action