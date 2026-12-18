from setuptools import setup

setup(
    name="viom",
    version="1.0",
    description="VIOM - Hide code inside images",
    py_modules=["viom"],
    entry_points={
        "console_scripts": [
            "viom=viom:main",
        ],
    },
)
