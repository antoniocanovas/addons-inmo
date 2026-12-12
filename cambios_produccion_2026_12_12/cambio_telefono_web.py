import json
View = env["ir.ui.view"]
NEW_TXT, NEW_TEL = "+34 910 07 50 57", "tel:+34910075057"
REPL = [
    ("tel:+1 (650) 555-0111", NEW_TEL), ("+1 (650) 555-0111", NEW_TXT),
    ("tel:+34607987171", NEW_TEL), ("+34 607 98 71 71", NEW_TXT),
    ("+1 555-555-5556", NEW_TXT),
]
RESTOS = ("555-5556", "555-0111", "607987171", "607 98 71 71")

# 1) Copia de /contactus especifica para la web 1 (mismo mecanismo que el editor)
generic = View.browse(3561)
View.with_context(website_id=1).browse(3561).write({"name": generic.name})
specific = View.with_context(active_test=False).search([("key", "=", "website.contactus"), ("website_id", "=", 1)])
assert len(specific) == 1, specific
print("contactus especifica:", specific.id)

# 2) Reemplazos en todos los idiomas
for vid in (specific.id, 3872):
    env.cr.execute("select arch_db from ir_ui_view where id=%s", (vid,))
    arch = env.cr.fetchone()[0]
    new = {}
    for lang, txt in arch.items():
        t = txt
        for a, b in REPL:
            t = t.replace(a, b)
        new[lang] = t
        print(vid, lang, "cambiado" if t != txt else "sin cambios", "| restos:", [r for r in RESTOS if r in t])
    env.cr.execute(
        "update ir_ui_view set arch_db=%s::jsonb, write_date=(now() at time zone %s) where id=%s",
        (json.dumps(new), "UTC", vid),
    )
View.invalidate_model()

# 3) Validar y renderizar antes de confirmar
for v in View.browse([specific.id, 3872]):
    v._check_xml()
env.registry.clear_cache("templates")
env.cr.commit()
env.registry.signal_changes()
print("OK commit")
