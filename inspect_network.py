import xml.etree.ElementTree as ET

file_path = "simulation/network/grid.net.xml"

tree = ET.parse(file_path)
root = tree.getroot()

print("\n=== JUNCTIONS ===")

for junction in root.findall("junction"):
    if junction.get("type") != "internal":
        print(junction.get("id"))

print("\n=== ROADS (EDGES) ===")

for edge in root.findall("edge"):
    edge_id = edge.get("id")

    if not edge_id.startswith(":"):
        print(
            "Edge:", edge_id,
            "| From:", edge.get("from"),
            "| To:", edge.get("to")
        )