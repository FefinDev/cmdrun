from setuptools import setup, find_packages

setup(
    name="cmdrun",
    version="1.0.0",
    description="Run shell commands with persistent directory context and full logging.",
    author="",
    python_requires=">=3.9",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Operating System :: OS Independent",
    ],
)