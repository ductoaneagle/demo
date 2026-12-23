import xml.etree.ElementTree as ET

xml_path = "D:\\3. PROJECT\\PYTHON\\demo\\test\\servo_config.xml"
tree = ET.parse(xml_path)
root = tree.getroot()

# Read XML content
# for axis in root.findall("Axis"):
#     name = axis.get("name")

#     speed = int(axis.findtext("Speed", "0"))
#     acceleration = int(axis.findtext("Acceleration", "0"))
#     deceleration = int(axis.findtext("Deceleration", "0"))

#     print(f"Axis: {name}")
#     print(f"Speed: {speed}")
#     print(f"Acceleration: {acceleration}")
#     print(f"Deceleration: {deceleration}")
#     print("-------------------------------")

# Add sub element into XML
for axis in root.findall("Axis"):
    name = axis.get("name")
    if name == "X":
        torque = axis.find("Torque")
        if torque is None:
            torque = ET.SubElement(axis, "Torque")
        torque.text = "250"
        ET.indent(tree, space="    ")
        tree.write(
            xml_path,
            encoding="utf-8",
            xml_declaration= True
        )