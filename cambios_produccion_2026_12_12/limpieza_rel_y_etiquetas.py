# 1) Filas huerfanas de documentos (sin ticket / sin contrato) + NOT NULL
cr = env.cr
cr.execute("delete from x_drivedoc_ticket_rel where x_ticket_id is null returning id, x_drivedoc_id")
print("ticket_rel borradas:", cr.fetchall())
cr.execute("delete from x_drivedoc_contrato_rel where x_contrato_id is null returning id, x_drivedoc_id")
print("contrato_rel borradas:", cr.fetchall())
cr.execute("alter table x_drivedoc_ticket_rel alter column x_ticket_id set not null")
cr.execute("alter table x_drivedoc_contrato_rel alter column x_contrato_id set not null")
print("NOT NULL añadido")

# 2) Etiquetas de crm.lead: Requerimientos (izquierda) / Esta propuesta (derecha)
PAREJAS = {  # campo requerimiento, campo propuesta, etiqueta base
    "Alquiler": ("x_para_alquiler_id", "x_con_para_alquiler_id"),
    "Aseos": ("x_aseos_id", "x_con_aseos_id"),
    "Habitaciones": ("x_habitaciones_id", "x_con_habitaciones_id"),
    "Tipo de inmueble": ("x_tipo_inmueble_id", "x_con_tipo_inmueble_id"),
    "Vacacional": ("x_para_vacacional", "x_con_para_vacacional_id"),
    "Venta": ("x_para_comprar_id", "x_con_para_comprar_id"),
    "Zona": ("x_zona_id", "x_con_zona_id"),
}
Fields = env["ir.model.fields"]
for base, (req, prop) in PAREJAS.items():
    for name, suf in ((req, "requerimiento"), (prop, "propuesta")):
        f = Fields._get("crm.lead", name)
        assert f and f.state == "manual", name
        label = f"{base} ({suf})"
        for lang in ("en_US", "es_ES"):
            f.with_context(lang=lang).field_description = label
        print(f"  {name:28} -> {label}")
cr.commit()
env.registry.signal_changes()
print("OK commit")
