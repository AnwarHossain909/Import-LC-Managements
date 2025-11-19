/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { Component, onWillStart, useState, xml } from "@odoo/owl";

class ImportLcDashboard extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        
        this.state = useState({
            draft: 0,
            posted: 0,
            po: 0,
            bill: 0,
            top_users: [],
            top_product: [],
            filter_value: 'day',
            loading: true
        });

        onWillStart(() => this.loadDashboardData());
    }

    async loadDashboardData(filterType = 'day', fromDate = null, toDate = null) {
        try {
            this.state.loading = true;
            let route = '/http/import_lc_dashboard';
            
            // Set route based on filter type
            if (filterType === 'day') {
                route = '/http/import_lc_dashboard_day';
            } else if (filterType === 'this_week') {
                route = '/http/import_lc_dashboard_week';
            } else if (filterType === 'this_month') {
                route = '/http/import_lc_dashboard_month';
            } else if (filterType === 'this_year') {
                route = '/http/import_lc_dashboard_year';
            } else if (filterType === 'custom' && fromDate && toDate) {
                route = `/http/import_lc_dashboard_custom?from_date=${fromDate}&to_date=${toDate}`;
            }

            const response = await fetch(route);
            const result = await response.json();
            
            this.updateState(result);
            this.state.loading = false;
            
        } catch (error) {
            console.error("Dashboard data loading error:", error);
            this.updateState({
                draft: 0,
                posted: 0,
                po: 0,
                bill: 0,
                top_users: [],
                top_product: []
            });
            this.state.loading = false;
        }
    }

    updateState(result) {
        this.state.draft = result.draft || 0;
        this.state.posted = result.posted || 0;
        this.state.po = result.po || 0;
        this.state.bill = result.bill || 0;
        this.state.top_users = result.top_users || [];
        this.state.top_product = result.top_product || [];
    }

    onFilterChange(ev) {
        const value = ev.target.value;
        this.state.filter_value = value;
        
        if (value !== 'custom') {
            this.loadDashboardData(value);
        }
    }

    onCustomDateApply() {
        const fromDate = document.getElementById("fromDate")?.value;
        const toDate = document.getElementById("toDate")?.value;
        
        if (fromDate && toDate) {
            this.loadDashboardData('custom', fromDate, toDate);
        } else {
            alert("Please select both from and to dates.");
        }
    }

    onCardClick(statusType) {
        const domains = {
            'draft': [['status', '=', 'draft']],
            'posted': [['status', '=', 'posted']],
            'po': [['status', '=', 'po']],
            'bill': [['status', '=', 'bill']]
        };

        this.action.doAction({
            type: 'ir.actions.act_window',
            res_model: 'cost.analysis',
            name: this.getActionName(statusType),
            view_mode: 'list,form',
            domain: domains[statusType] || [],
            views: [[false, 'list'], [false, 'form']],
        });
    }

    getActionName(statusType) {
        const names = {
            'draft': 'Draft LCs',
            'posted': 'Posted LCs', 
            'po': 'Purchase Order LCs',
            'bill': 'Billed LCs'
        };
        return names[statusType] || 'LC Management';
    }
}

// XML Template
ImportLcDashboard.template = xml`
<div class="o_import_lc_dashboard bg-light p-3" style="min-height: 100vh;">
    <!-- Loading State -->
    <div t-if="state.loading" class="text-center p-4">
        <div class="spinner-border text-primary" role="status">
            <span class="visually-hidden">Loading...</span>
        </div>
        <p class="mt-2">Loading dashboard data...</p>
    </div>

    <!-- Dashboard Content -->
    <div t-else="" class="dashboard-content">
        <!-- Filter Section -->
        <div class="row mb-4">
            <div class="col"></div>
            <div class="col-md-4 d-flex justify-content-end bg-light p-3 rounded" style="margin-top: 20px; margin-right: 20px;">
                <div class="d-flex align-items-center gap-2 mb-2">
                    <label for="fromDate" class="form-label mb-0">From:</label>
                    <input type="date" id="fromDate" class="form-control form-control-sm"/>
                    <label for="toDate" class="form-label mb-0">To:</label>
                    <input type="date" id="toDate" class="form-control form-control-sm"/>
                    <button class="btn btn-primary btn-sm" t-on-click="onCustomDateApply">Apply</button>
                </div>
                <b class="mx-2" style="white-space: nowrap; padding-top: 8px;">Filter by:</b>
                <select class="form-select form-select-sm" t-on-change="onFilterChange">
                    <option value="day" selected="">Today</option>
                    <option value="this_week">This Week</option>
                    <option value="this_month">This Month</option>
                    <option value="this_year">This Year</option>
                    <option value="custom">Custom</option>
                </select>
            </div>
        </div>

        <!-- Dashboard Cards -->
        <div class="row g-3 mb-4">
            <!-- Draft Card - Light Blue Background -->
            <div class="col-xl-3 col-lg-6 col-md-6">
                <div class="card shadow-sm card-hover" t-on-click="() => this.onCardClick('draft')" style="background: linear-gradient(135deg, #e3f2fd, #bbdefb); border: none;">
                    <div class="card-body text-center">
                        <h5 class="card-title" style="color: #0564d1ff;">
                            <i class="fa fa-file-text me-2"></i>Draft
                        </h5>
                        <h2 style="color: #0564d1ff;" t-esc="state.draft"/>
                    </div>
                </div>
            </div>

            <!-- Posted Card - Light Green Background -->
            <div class="col-xl-3 col-lg-6 col-md-6">
                <div class="card shadow-sm card-hover" t-on-click="() => this.onCardClick('posted')" style="background: linear-gradient(135deg, #e8f5e8, #c8e6c9); border: none;">
                    <div class="card-body text-center">
                        <h5 class="card-title" style="color: #2e7d32;">
                            <i class="fa fa-check-circle me-2"></i>Posted
                        </h5>
                        <h2 style="color: #2e7d32;" t-esc="state.posted"/>
                    </div>
                </div>
            </div>

            <!-- PO Card - Light Orange Background -->
            <div class="col-xl-3 col-lg-6 col-md-6">
                <div class="card shadow-sm card-hover" t-on-click="() => this.onCardClick('po')" style="background: linear-gradient(135deg, #fff3e0, #ffe0b2); border: none;">
                    <div class="card-body text-center">
                        <h5 class="card-title" style="color: #ef6c00;">
                            <i class="fa fa-shopping-cart me-2"></i>PO
                        </h5>
                        <h2 style="color: #ef6c00;" t-esc="state.po"/>
                    </div>
                </div>
            </div>

            <!-- Bill Card - Light Red Background -->
            <div class="col-xl-3 col-lg-6 col-md-6">
                <div class="card shadow-sm card-hover" t-on-click="() => this.onCardClick('bill')" style="background: linear-gradient(135deg, #ffebee, #ffcdd2); border: none;">
                    <div class="card-body text-center">
                        <h5 class="card-title" style="color: #c62828;">
                            <i class="fa fa-file-invoice-dollar me-2"></i>Bill
                        </h5>
                        <h2 style="color: #c62828;" t-esc="state.bill"/>
                    </div>
                </div>
            </div>
        </div>

        <!-- Data Tables Section -->
        <div class="row g-4">
            <!-- Top 5 LC Table -->
            <div class="col-xl-6 col-lg-12">
                <div class="card shadow-sm">
                    <div class="card-header bg-primary text-white">
                        <h5 class="card-title mb-0">Top 5 LC</h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-striped table-hover">
                                <thead class="table-light">
                                    <tr>
                                        <th>Partner</th>
                                        <th>Bank Partner</th>
                                        <th>Account Name</th>
                                        <th>Currency</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <t t-foreach="state.top_users" t-as="user" t-key="user_index">
                                        <tr>
                                            <td t-esc="user.partner_id"/>
                                            <td t-esc="user.bank_partner_id"/>
                                            <td t-esc="user.ac_name"/>
                                            <td t-esc="user.currency_id"/>
                                        </tr>
                                    </t>
                                    <tr t-if="state.top_users.length === 0">
                                        <td colspan="4" class="text-center text-muted">No data available</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Last 5 Products Table -->
            <div class="col-xl-6 col-lg-12">
                <div class="card shadow-sm">
                    <div class="card-header bg-success text-white">
                        <h5 class="card-title mb-0">Last 5 Products</h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-striped table-hover">
                                <thead class="table-light">
                                    <tr>
                                        <th>Product</th>
                                        <th>Unit Price</th>
                                        <th>Quantity</th>
                                        <th>Price Global</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <t t-foreach="state.top_product" t-as="product" t-key="product_index">
                                        <tr>
                                            <td t-esc="product.product_id"/>
                                            <td t-esc="product.unit_price"/>
                                            <td t-esc="product.quantity"/>
                                            <td t-esc="product.price_global"/>
                                        </tr>
                                    </t>
                                    <tr t-if="state.top_product.length === 0">
                                        <td colspan="4" class="text-center text-muted">No data available</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>`;

// CSS for hover effects
ImportLcDashboard.style = `
.card-hover {
    transition: transform 0.2s ease-in-out, box-shadow 0.2s ease-in-out;
    cursor: pointer;
}
.card-hover:hover {
    transform: translateY(-5px);
    box-shadow: 0 8px 16px rgba(0,0,0,0.2) !important;
}
`;

// Register the component
registry.category("actions").add("ov_cost_analysis.dashboard_action", ImportLcDashboard);

export default ImportLcDashboard;