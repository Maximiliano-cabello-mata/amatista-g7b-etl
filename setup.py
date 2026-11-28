# [REVISION 2026-11-27] Empaquetado para 'shub deploy' (Zyte): solo registra los settings de Scrapy.
# Automatically created by: shub deploy

from setuptools import setup, find_packages

setup(
    name         = 'project',
    version      = '1.0',
    packages     = find_packages(),
    entry_points = {'scrapy': ['settings = motor_extraccion.settings']},
)
