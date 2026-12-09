"""Controller katmanı: HTTP uç noktaları (Flask blueprint'leri).

Bu paketteki *_controller.py modüllerinde tanımlanan tüm Blueprint nesneleri
otomatik olarak kaydedilir; yeni bir controller eklemek için burayı değiştirmek
gerekmez.
"""

import importlib
import pkgutil

from flask import Blueprint


def register_blueprints(app):
    for module_info in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
        if not module_info.name.endswith("_controller"):
            continue
        module = importlib.import_module(f"{__name__}.{module_info.name}")
        for value in vars(module).values():
            if isinstance(value, Blueprint) and value.name not in app.blueprints:
                app.register_blueprint(value)
