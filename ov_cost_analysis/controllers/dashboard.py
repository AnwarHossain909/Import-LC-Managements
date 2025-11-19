import json
from odoo import http
from odoo.http import request
import datetime as DT


class ImportLcDashboard(http.Controller):

    def _get_dashboard_data(self, domain=None):
        """Common method to get dashboard data with optional domain filter"""
        if domain is None:
            domain = []
        
        try:
            # Status counts
            draft = request.env["cost.analysis"].search_count(domain + [('status', '=', 'draft')])
            posted = request.env["cost.analysis"].search_count(domain + [('status', '=', 'posted')])
            po = request.env["cost.analysis"].search_count(domain + [('status', '=', 'po')])
            bill = request.env["cost.analysis"].search_count(domain + [('status', '=', 'bill')])

            # Top LC entries by value
            lc_entries = request.env['cost.analysis'].search(
                domain,
                limit=5,
                order='lc_value desc'
            )
            
            # Recent LC entries for products
            product_wise_lc_entries = request.env['cost.analysis'].search(
                domain,
                limit=5,
                order='create_date desc'
            )

            # Top users data
            top_users_data = []
            for user in lc_entries:
                top_users_data.append({
                    'id': user.id,
                    'partner_id': user.partner_id.name or '',
                    'bank_partner_id': user.bank_partner_id.name or '',
                    'ac_name': user.ac_name or '',
                    'currency_id': user.currency_id.name or ''
                })

            # Top product data
            top_product_data = []
            product_count = 0
            for lc_entry in product_wise_lc_entries:
                if product_count >= 5:
                    break
                if hasattr(lc_entry, 'product_list_ids') and lc_entry.product_list_ids:
                    for product in lc_entry.product_list_ids:
                        if product_count >= 5:
                            break
                        top_product_data.append({
                            'id': product.id,
                            'product_id': product.product_id.name or '',
                            'unit_price': product.unit_price,
                            'quantity': product.quantity,
                            'price_global': product.price_global
                        })
                        product_count += 1

            dashboard_values = {
                'draft': draft,
                'posted': posted,
                'po': po,
                'bill': bill,
                'top_users': top_users_data,
                'top_product': top_product_data,
            }
            return dashboard_values
            
        except Exception as e:
            return {
                'draft': 0,
                'posted': 0,
                'po': 0,
                'bill': 0,
                'top_users': [],
                'top_product': [],
                'error': str(e)
            }

    # JSON endpoints (for JavaScript dashboard)
    @http.route(['/http/import_lc_dashboard'], type='json', auth='user')
    def import_lc_dashboard_json(self, **kwargs):
        """All records - JSON"""
        return self._get_dashboard_data()

    @http.route(['/http/import_lc_dashboard_day'], type='json', auth='user')
    def import_lc_dashboard_day_json(self, **kwargs):
        """Today's records - JSON"""
        today = DT.date.today()
        start_of_day = DT.datetime.combine(today, DT.time.min)
        end_of_day = DT.datetime.combine(today, DT.time.max)
        domain = [('create_date', '>=', start_of_day), ('create_date', '<=', end_of_day)]
        return self._get_dashboard_data(domain)

    @http.route(['/http/import_lc_dashboard_week'], type='json', auth='user')
    def import_lc_dashboard_week_json(self, **kwargs):
        """This week's records - JSON"""
        today = DT.date.today()
        start_of_week = today - DT.timedelta(days=today.weekday())
        end_of_week = start_of_week + DT.timedelta(days=6)
        start_datetime = DT.datetime.combine(start_of_week, DT.time.min)
        end_datetime = DT.datetime.combine(end_of_week, DT.time.max)
        domain = [('create_date', '>=', start_datetime), ('create_date', '<=', end_datetime)]
        return self._get_dashboard_data(domain)

    @http.route(['/http/import_lc_dashboard_month'], type='json', auth='user')
    def import_lc_dashboard_month_json(self, **kwargs):
        """This month's records - JSON"""
        today = DT.date.today()
        start_of_month = today.replace(day=1)
        next_month = start_of_month.replace(day=28) + DT.timedelta(days=4)
        end_of_month = next_month - DT.timedelta(days=next_month.day)
        start_datetime = DT.datetime.combine(start_of_month, DT.time.min)
        end_datetime = DT.datetime.combine(end_of_month, DT.time.max)
        domain = [('create_date', '>=', start_datetime), ('create_date', '<=', end_datetime)]
        return self._get_dashboard_data(domain)

    @http.route(['/http/import_lc_dashboard_year'], type='json', auth='user')
    def import_lc_dashboard_year_json(self, **kwargs):
        """This year's records - JSON"""
        today = DT.date.today()
        start_of_year = today.replace(month=1, day=1)
        end_of_year = today.replace(month=12, day=31)
        start_datetime = DT.datetime.combine(start_of_year, DT.time.min)
        end_datetime = DT.datetime.combine(end_of_year, DT.time.max)
        domain = [('create_date', '>=', start_datetime), ('create_date', '<=', end_datetime)]
        return self._get_dashboard_data(domain)

    @http.route(['/http/import_lc_dashboard_custom'], type='json', auth='user')
    def import_lc_dashboard_custom_json(self, from_date=None, to_date=None, **kwargs):
        """Custom date range - JSON"""
        if not from_date or not to_date:
            return {'error': 'Both from_date and to_date are required'}

        try:
            from_date_dt = DT.datetime.strptime(from_date, '%Y-%m-%d')
            to_date_dt = DT.datetime.strptime(to_date, '%Y-%m-%d')
            start_datetime = DT.datetime.combine(from_date_dt, DT.time.min)
            end_datetime = DT.datetime.combine(to_date_dt, DT.time.max)
        except ValueError:
            return {'error': 'Invalid date format. Use YYYY-MM-DD'}

        domain = [('create_date', '>=', start_datetime), ('create_date', '<=', end_datetime)]
        return self._get_dashboard_data(domain)

    # HTTP endpoints (for direct browser testing)
    @http.route(['/http/test/import_lc_dashboard'], type='http', auth="user", methods=['GET'])
    def import_lc_dashboard_http_test(self, **kwargs):
        """Test route - HTTP"""
        dashboard_data = self._get_dashboard_data()
        return request.make_response(
            json.dumps(dashboard_data, default=str, indent=2),
            headers=[('Content-Type', 'application/json')]
        )

    # Debug routes
    @http.route(['/http/debug_registry'], type='http', auth="user", methods=['GET'])
    def debug_registry(self, **kwargs):
        """Debug the Odoo registry"""
        debug_info = {
            'registry_models_count': len(request.env.registry.models),
            'cost_analysis_in_registry': 'cost.analysis' in request.env.registry.models,
            'all_models_with_cost': [m for m in request.env.registry.models if 'cost' in m],
        }
        
        try:
            if 'cost.analysis' in request.env.registry.models:
                model_obj = request.env['cost.analysis']
                debug_info['direct_access'] = 'success'
                debug_info['record_count'] = model_obj.search_count([])
                
                # Test a few records
                test_records = model_obj.search([], limit=3)
                debug_info['test_records'] = [{
                    'id': rec.id,
                    'name': rec.name,
                    'status': rec.status
                } for rec in test_records]
            else:
                debug_info['direct_access'] = 'model_not_in_registry'
        except Exception as e:
            debug_info['direct_access_error'] = str(e)
        
        return request.make_response(
            json.dumps(debug_info, default=str, indent=2),
            headers=[('Content-Type', 'application/json')]
        )

    @http.route(['/http/check_module'], type='http', auth="user", methods=['GET'])
    def check_module(self, **kwargs):
        """Check if the module is properly installed"""
        debug_info = {'module_status': {}}
        
        module_obj = request.env['ir.module.module']
        module = module_obj.search([('name', '=', 'ov_cost_analysis')], limit=1)
        
        if module:
            debug_info['module_status'] = {
                'name': module.name,
                'state': module.state,
                'latest_version': module.latest_version,
            }
            
            # Check if models are loaded
            debug_info['models_loaded'] = {
                'cost.analysis': 'cost.analysis' in request.env.registry.models,
                'document.history': 'document.history' in request.env.registry.models,
                'product.list': 'product.list' in request.env.registry.models,
            }
        else:
            debug_info['module_status'] = {'error': 'Module not found'}
            
        return request.make_response(
            json.dumps(debug_info, default=str, indent=2),
            headers=[('Content-Type', 'application/json')]
        )