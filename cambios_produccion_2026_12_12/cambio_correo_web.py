import json
View = env["ir.ui.view"]
for vid in (3872, 5736):
    env.cr.execute("select arch_db from ir_ui_view where id=%s", (vid,))
    arch = env.cr.fetchone()[0]
    new = {}
    for lang, txt in arch.items():
        t = txt.replace("info@yourcompany.example.com", "info@inmopolt.com").replace("info@sucompañía.example.com", "info@inmopolt.com")
        new[lang] = t
        print(vid, lang, "cambiado" if t != txt else "sin cambios", "| restos:", "example.com" in t)
        assert "example.com" not in t
    env.cr.execute("update ir_ui_view set arch_db=%s::jsonb, write_date=(now() at time zone %s) where id=%s",
                   (json.dumps(new), "UTC", vid))
View.invalidate_model()
for v in View.browse([3872, 5736]):
    v._check_xml()
env.registry.clear_cache("templates")
env.cr.commit()
env.registry.signal_changes()
print("OK commit")
