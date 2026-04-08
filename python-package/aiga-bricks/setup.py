"""
AIGA Bricks - 游戏模块开发工具包

为 AIGA (AI Game Arena) 游戏模块开发提供共享类和工具。
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="aiga-bricks",
    version="0.1.0",
    author="AIGA Contributors",
    author_email="",
    description="AIGA 游戏模块开发工具包",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/aiga/ai-game-arena",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.10",
    install_requires=[
        # 目前无第三方依赖
    ],
)
