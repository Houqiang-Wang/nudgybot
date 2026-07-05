from setuptools import setup

package_name = "nudgy_bringup"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", ["launch/head.launch.py"]),
        ("share/" + package_name + "/config", [
            "config/nudgy_params.yaml",
        ]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    author="NudgyBot Team",
    author_email="user@example.com",
    description="ROS2 bringup for NudgyBot desktop companion robot",
    license="MIT",
)
