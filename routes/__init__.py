"""Registrasi blueprint."""


def register_blueprints(app):
    from . import auth, dashboard, import_data, kerusakan, laporan, pengaturan, prediksi, ruas, training, users

    for mod in (auth, dashboard, ruas, kerusakan, import_data, training, prediksi, laporan, users, pengaturan):
        app.register_blueprint(mod.bp)
