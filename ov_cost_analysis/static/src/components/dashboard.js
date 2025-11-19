// /** @odoo-module **/

// import { Component, useState, onMounted } from '@odoo/owl';
// import { registry } from '@web/core/registry';
// import { jsonrpc } from "@web/core/network/rpc_service";

// class ImportLcDashboard extends Component {
//     static template = 'ImportLcDashBoard';

//     setup() {
//         // Initialize the required services
//         this.orm = this.env.services.orm;
//         this.actionService = this.env.services.action;

//         // State for holding the dashboard values
//         this.state = useState({
//             draftValue: 0,
//             postedValue: 0,
//             poValue: 0,
//             billValue: 0,
//             topUsers: [],
//             topProducts: []
//         });

//         // Fetching initial dashboard data
//         onMounted(() => {
//             this.fetchDashboardData();
//         });
//     }

//     // Method to fetch the dashboard data
//     async fetchDashboardData(controller = '/import_lc_dashboard', fromDate = null, toDate = null) {
//         let params = {};
//         if (fromDate && toDate) {
//             params.from_date = fromDate;
//             params.to_date = toDate;
//         }

//         const res = await jsonrpc(controller, params);

//         this.state.draftValue = res.draft;
//         this.state.postedValue = res.posted;
//         this.state.poValue = res.po;
//         this.state.billValue = res.bill;
//         this.state.topUsers = res.top_users || [];
//         this.state.topProducts = res.top_product || [];
//     }

//     // Method to view records with specific state and view
//     async viewRecords(state, model, viewName, fromDate = null, toDate = null) {
//         // Define the domain for filtering records by state
//         const domain = [
//             ['status', '=', state], 
//         ];
    
//         // Add date range to the domain if provided
//         if (fromDate && toDate) {
//             domain.push(['create_date', '>=', fromDate]);
//             domain.push(['create_date', '<=', toDate]);
//         }
    
//         // Search for the view res_id using ir.model.data and the viewName
//         const list_view = await this.orm.searchRead("ir.model.data", [['name', '=', viewName]], ['res_id']);
    
//         // Trigger action to show the records with the defined domain
//         this.actionService.doAction({
//             type: "ir.actions.act_window",
//             name: state.charAt(0).toUpperCase() + state.slice(1),
//             res_model: model,
//             domain: domain,
//             views: [
//                 [list_view.length > 0 ? list_view[0].res_id : false, "list"],
//                 [false, "form"],
//             ]
//         });
//     }

//     // Click handler for the "New" state
//     async onDraftClick() {
//         await this.viewRecords('draft', 'cost.analysis', 'cost_analysis_draft_tree_view');
//     }

//     // Click handler for the "Posted" state
//     async onPostedClick() {
//         await this.viewRecords('posted', 'cost.analysis', 'cost_analysis_posted_tree_view');
//     }

//     // Click handler for the "Purchase Order" state
//     async onPOClick() {
//         await this.viewRecords('po', 'cost.analysis', 'cost_analysis_po_tree_view');
//     }

//     // Click handler for the "Bill" state
//     async onBillClick() {
//         await this.viewRecords('bill', 'cost.analysis', 'cost_analysis_bill_tree_view');
//     }

//     // Method for handling the date filter selection
//     onFilterChange(ev) {
//         const value = ev.target.value;
//         let controller = "";

//         switch (value) {
//             case 'day':
//                 controller = '/import_lc_dashboard_day';
//                 break;
//             case 'this_week':
//                 controller = '/import_lc_dashboard_week';
//                 break;
//             case 'this_month':
//                 controller = '/import_lc_dashboard_month';
//                 break;
//             case 'this_year':
//                 controller = '/import_lc_dashboard_year';
//                 break;
//         }

//         if (controller) {
//             this.fetchDashboardData(controller);
//         }
//     }

//     // Method for applying custom date range filter
//     onApplyCustomDate() {
//         const fromDate = document.getElementById("fromDate").value;
//         const toDate = document.getElementById("toDate").value;

//         if (fromDate && toDate) {
//             this.fetchDashboardData('/import_lc_dashboard_custom', fromDate, toDate);
//         } else {
//             alert("Please select both from and to dates.");
//         }
//     }
// }

// // Register the action for Odoo 17
// registry.category("actions").add("ofy_import_lc_management", ImportLcDashboard);

// export default ImportLcDashboard;
