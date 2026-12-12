import json, re
View = env["ir.ui.view"]
vid = 2610
OLD_ANCHOR = "<xpath expr=\"//button[@name='action_get_attachment_tree_view']\" position=\"after\">"
NEW_ANCHOR = "<xpath expr=\"//div[@name='button_box']\" position=\"inside\">"
RE_CUSTOMER = re.compile(
    r"\s*<xpath expr=\"//div\[@name='button_box'\]\" position=\"inside\">\s*"
    r"<button class=\"oe_stat_button\" name=\"open_customer_tickets\".*?</xpath>", re.S)

env.cr.execute("select arch_db, active from ir_ui_view where id=%s", (vid,))
arch, active = env.cr.fetchone()
print("activa antes:", active)
new = {}
for lang, txt in arch.items():
    t = txt.replace(OLD_ANCHOR, NEW_ANCHOR)
    t, n = RE_CUSTOMER.subn("", t)
    new[lang] = t
    print(lang, "| anclas viejas restantes:", OLD_ANCHOR in t, "| bloque open_customer_tickets quitado:", n,
          "| open_customer_tickets restante:", "open_customer_tickets" in t)
    assert OLD_ANCHOR not in t and "open_customer_tickets" not in t and n == 1
env.cr.execute("update ir_ui_view set arch_db=%s::jsonb, write_date=(now() at time zone %s) where id=%s",
               (json.dumps(new), "UTC", vid))
View.invalidate_model()
View.browse(vid).write({"active": True})   # write por ORM: valida la vista
env.registry.clear_cache("templates")
arch_final = env["helpdesk.ticket"].get_view(view_type="form")["arch"]
for k in ("x_inmueble_id", "x_contrato_id", "x_ticket_enlazado_id", "x_drivedoc_ids", "x_drivedoc_enlazado_ids",
          "Propietario como seguidor", "Cliente como seguidor", "action_open_helpdesk_ticket"):
    print(f"  {k:28} en formulario: {k in arch_final}")
    assert k in arch_final, k
env.cr.commit()
env.registry.signal_changes()
print("OK commit")
print("----- ARCH FINAL es_ES -----")
print(new.get("es_ES") or new["en_US"])
