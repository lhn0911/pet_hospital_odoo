# -*- coding: utf-8 -*-


{
    'name': 'Pet Hospital',
    'version': '1.0',
    'category': 'Services',
    'summary': 'Quản lý bệnh viện thú cưng',
    'description': """
        Module quản lý bệnh viện thú cưng
        =====================================
        - Quản lý thông tin thú cưng
        - Quản lý loại và giống thú cưng
        - Liên kết với chủ nuôi (Partner)
        - Quản lý dịch vụ spa/khám
    """,
    'author': 'Your Company',
    'depends': ['base', 'product', 'mail'],
    'data': [
        'security/pet_security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'data/demo_data.xml',
        'data/sequence.xml',
        'views/pet_type_views.xml',
        'views/pet_views.xml',
        'views/pet_appointment_views.xml',
        'views/pet_booking_views.xml',
        'views/res_partner_views.xml',
        'views/product_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'author': 'LHN0911',
    'license': 'LGPL-3',
}
