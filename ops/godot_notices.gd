extends SceneTree
## Export notices from the same Godot runtime used to generate a tester build.
func _initialize() -> void:
	var path := OS.get_cmdline_user_args()[0]
	var out := FileAccess.open(path, FileAccess.WRITE)
	if not out:
		quit(1)
		return
	out.store_line("Godot Engine " + str(Engine.get_version_info().string))
	out.store_line(Engine.get_license_text())
	for part in Engine.get_copyright_info():
		out.store_line("\n" + part.name)
		for section in part.parts:
			for notice in section.copyright:
				out.store_line(notice)
			out.store_line(section.license)
	var licenses := Engine.get_license_info()
	for name in licenses:
		out.store_line("\n" + name + "\n" + licenses[name])
	out.close()
	quit()
