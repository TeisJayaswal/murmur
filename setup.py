"""Setup script for Murmur."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="murmur",
    version="0.1.0",
    author="Teis Jayaswal",
    author_email="",
    description="A macOS menu bar app that quietly records your meetings and transcribes them locally",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/TeisJayaswal/murmur",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Environment :: MacOS X",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: MacOS :: MacOS X",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Multimedia :: Sound/Audio :: Capture/Recording",
    ],
    python_requires=">=3.10",
    install_requires=[
        "rumps>=0.4.0",
        "pyobjc-framework-ScreenCaptureKit",
        "pyobjc-framework-AVFoundation",
        "faster-whisper>=0.10.0",
        "pynput>=1.7.6",
        "python-dotenv>=1.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=8.0.0",
            "pytest-cov>=4.0.0",
            "pytest-watch>=4.2.0",
            "pytest-mock>=3.12.0",
            "ruff>=0.1.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "murmur=src.app:main",
        ],
    },
)
