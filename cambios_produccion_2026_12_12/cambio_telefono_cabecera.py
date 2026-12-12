import json
View = env["ir.ui.view"]
REPL = [("tel:+1 555-555-5556", "tel:+34910075057"), ("+1 555-555-5556", "+34 910 07 50 57")]
vid = 5736
env.cr.execute("select arch_db from ir_ui_view where id=%s", (vid,))
arch = env.cr.fetchone()[0]
new = {}
for lang, txt in arch.items():
    t = txt
    for a, b in REPL:
        t = t.replace(a, b)
    new[lang] = t
    print(vid, lang, "cambiado" if t != txt else "sin cambios", "| restos:", "555-5556" in t)
env.cr.execute("update ir_ui_view set arch_db=%s::jsonb, write_date=(now() at time zone %s) where id=%s", (json.dumps(new), "UTC", vid))
View.invalidate_model()
View.browse(vid)._check_xml()
env.registry.clear_cache("templates")
env.cr.commit()
env.registry.signal_changes()
print("OK commit")
