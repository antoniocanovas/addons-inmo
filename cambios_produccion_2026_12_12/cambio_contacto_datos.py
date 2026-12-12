import json
View = env["ir.ui.view"]
vid = 5740  # website.contactus especifica de la web 1
v = View.browse(vid)
assert v.key == "website.contactus" and v.website_id.id == 1, (v.key, v.website_id)
REPL = [
    ("<h5>My Company</h5>", "<h5>INMOPOLT Gestión Inmobiliaria S.L.</h5>"),
    ("<h5>Mi Compañía</h5>", "<h5>INMOPOLT Gestión Inmobiliaria S.L.</h5>"),
    ("3575 Fake Buena Vista Avenue", "Avenida Juan Carlos I, 68, 30700 Torre Pacheco (Murcia)"),
    ("info@yourcompany.example.com", "info@inmopolt.com"),
    ("info@sucompañía.example.com", "info@inmopolt.com"),
]
RESTOS = ("My Company", "Mi Compañía", "Fake", "example.com")
env.cr.execute("select arch_db from ir_ui_view where id=%s", (vid,))
arch = env.cr.fetchone()[0]
new = {}
for lang, txt in arch.items():
    t = txt
    for a, b in REPL:
        t = t.replace(a, b)
    new[lang] = t
    restos = [r for r in RESTOS if r in t]
    print(vid, lang, "cambiado" if t != txt else "sin cambios", "| restos:", restos)
    assert not restos, restos
env.cr.execute("update ir_ui_view set arch_db=%s::jsonb, write_date=(now() at time zone %s) where id=%s",
               (json.dumps(new), "UTC", vid))
View.invalidate_model()
v._check_xml()
env.registry.clear_cache("templates")
env.cr.commit()
env.registry.signal_changes()
print("OK commit")
