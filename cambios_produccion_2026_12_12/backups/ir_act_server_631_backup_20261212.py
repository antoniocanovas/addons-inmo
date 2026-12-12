# Crear recibo de propietario desde el de inquilino, desde botón para ello, en cuenta y diario específico:
#
if not record.x_propietario_id.id:
  raise UserError('Esta vivienda no tiene propietario asignado, no puedo hacer el recibo. Revísalo, gracias.')
  
reciboprop = env['account.move'].create({'journal_id':9, 'move_type':'in_invoice',
    'partner_id':record.x_propietario_id.id, 'x_reciboasociado_id':record.id, 'invoice_origin':record.invoice_origin})
record['x_reciboasociado_id'] = reciboprop

for li in record.invoice_line_ids:
  if not (li.analytic_distribution):
    raise UserError('Asigna un plan analítico a todas las líneas de la factura.')
  if not (li.product_id.property_account_expense_id.id):
    raise UserError('Asigna una cuenta contable de gasto en la ficha del producto. ' + li.product_id.name)
    
  if li.price_subtotal < 0:
    reciboprop['line_ids'] = [(0,0,{
          'product_id':li.product_id.id,
          'display_type':li.display_type,
          'name': li.product_id.name,
          'price_unit': abs(li.price_subtotal),
          'credit': abs(li.price_subtotal),
          'account_id': li.product_id.property_account_expense_id.id,
          'analytic_distribution':li.analytic_distribution,
          'partner_id': reciboprop.x_propietario_id.id
       }), (0, 0, {
          'name': record.name or '/',
          'debit': abs(li.price_subtotal),
          'account_id': 634,
          'partner_id': reciboprop.x_propietario_id.id,
# v15         'exclude_from_invoice_tab':True
       })]
  else:
    reciboprop['line_ids'] = [(0,0,{
          'product_id':li.product_id.id,
          'display_type':li.display_type,
          'name': li.product_id.name,
          'price_unit': abs(li.price_subtotal),
          'debit': li.price_subtotal,
          'account_id': li.product_id.property_account_expense_id.id,
          'analytic_distribution':li.analytic_distribution,
          'partner_id': reciboprop.x_propietario_id.id
       }), (0, 0, {
          'name': record.name or '/',
          'credit': li.price_subtotal,
          'account_id': 634,
          'partner_id': reciboprop.x_propietario_id.id,
# v15         'exclude_from_invoice_tab':True
       })]  
