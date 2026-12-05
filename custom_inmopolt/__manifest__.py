# © 2023 Serincloud ( https://www.ingenieriacloud.com )
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

{
    'name': 'Custom Inmopolt',
    'version': '19.0.1.0.1',
    'category': 'Sales',
    "license": "AGPL-3",
    'website': "https://ingenieriacloud.com",
    'summary': 'Inmopolt Customs',
    'author': 'Serincloud',
    'depends': [
        'sale_management',
        'account',
        'sale_subscription',
    ],
    'data': [
        'views/sale_order_views.xml',
        'views/res_company_views.xml',
        'views/report_invoice_views.xml',
        'data/automatic_actions.xml',
        'data/server_actions.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
}
