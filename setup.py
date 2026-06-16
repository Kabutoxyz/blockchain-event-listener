from setuptools import setup, find_packages

setup(
    name="blockchain-event-listener",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "requests>=2.28",
        "rich>=13.0",
        "click>=8.0",
        "web3>=6.0",
    ],
    entry_points={
        "console_scripts": [
            "event-listener=event_listener.cli:main",
        ],
    },
    author="Kabutoxyz",
    description="Listen to blockchain events in real-time",
    python_requires=">=3.9",
    license="MIT",
)
