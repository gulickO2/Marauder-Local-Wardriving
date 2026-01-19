import csv
import xml.etree.ElementTree as ET
from xml.dom import minidom
import argparse
import os
import sys

def rssi_to_color(rssi_value):
    """
    Convert RSSI value to a color gradient from green (-30) to red (-100)
    RSSI typically ranges from -30 (excellent) to -100 (poor)
    """
    try:
        rssi = float(rssi_value)
    except (ValueError, TypeError):
        return "http://maps.google.com/mapfiles/ms/icons/blue.png"  # Default blue for invalid RSSI
    
    # Normalize RSSI to 0-1 range (-30 to -100)
    if rssi > -30:
        rssi = -30
    elif rssi < -100:
        rssi = -100
    
    normalized = (rssi + 30) / (-100 + 30)  # Convert to 0-1 range
    
    # Create gradient from green (0) to red (1)
    if normalized < 0.5:
        # Green to Yellow
        return "http://maps.google.com/mapfiles/ms/icons/green.png"
    elif normalized < 0.75:
        # Yellow to Orange
        return "http://maps.google.com/mapfiles/ms/icons/yellow.png"
    else:
        # Orange to Red
        return "http://maps.google.com/mapfiles/ms/icons/red.png"

def create_kml_from_csv(csv_file_path, kml_file_path):
    # Check if input file exists
    if not os.path.exists(csv_file_path):
        print(f"✗ Error: Input file not found: {csv_file_path}")
        sys.exit(1)
    
    # Create the KML structure
    kml = ET.Element('kml', {
        'xmlns': 'http://www.opengis.net/kml/2.2',
        'xmlns:gx': 'http://www.google.com/kml/ext/2.2',
        'xmlns:xal': 'urn:oasis:names:tc:ciq:xsdschema:xAL:2.0',
        'xmlns:atom': 'http://www.w3.org/2005/Atom'
    })
    
    doc = ET.SubElement(kml, 'Document')
    ET.SubElement(doc, 'name').text = 'WiGLE_BLE_Devices'
    
    # Define styles for RSSI gradient
    styles = [
        ('excellentSignal', 'http://maps.google.com/mapfiles/ms/icons/green.png'),    # -30 to -50 dBm
        ('goodSignal', 'http://maps.google.com/mapfiles/ms/icons/yellow.png'),        # -50 to -65 dBm  
        ('fairSignal', 'http://maps.google.com/mapfiles/ms/icons/orange.png'),        # -65 to -80 dBm
        ('poorSignal', 'http://maps.google.com/mapfiles/ms/icons/red.png'),           # -80 to -100 dBm
        ('unknownSignal', 'http://maps.google.com/mapfiles/ms/icons/blue.png')        # Unknown RSSI
    ]
    
    for style_id, icon_url in styles:
        style = ET.SubElement(doc, 'Style', {'id': style_id})
        icon_style = ET.SubElement(style, 'IconStyle', {'id': f'{style_id}Style'})
        ET.SubElement(icon_style, 'scale').text = '1.0'
        ET.SubElement(icon_style, 'heading').text = '0.0'
        icon = ET.SubElement(icon_style, 'Icon')
        ET.SubElement(icon, 'href').text = icon_url
        ET.SubElement(icon, 'refreshInterval').text = '0.0'
        ET.SubElement(icon, 'viewRefreshTime').text = '0.0'
        ET.SubElement(icon, 'viewBoundScale').text = '0.0'
    
    # Create folders
    wifi_folder = ET.SubElement(doc, 'Folder')
    ET.SubElement(wifi_folder, 'name').text = 'Wifi Networks'
    
    cell_folder = ET.SubElement(doc, 'Folder')
    ET.SubElement(cell_folder, 'name').text = 'Cellular Networks'
    
    bt_folder = ET.SubElement(doc, 'Folder')
    ET.SubElement(bt_folder, 'name').text = 'Bluetooth Networks'
    
    # Parse CSV and create placemarks
    device_count = 0
    rssi_stats = {'excellent': 0, 'good': 0, 'fair': 0, 'poor': 0, 'unknown': 0}
    
    try:
        with open(csv_file_path, 'r', encoding='utf-8') as csvfile:
            # Skip the header line with app info
            next(csvfile)
            
            reader = csv.DictReader(csvfile)
            
            for row in reader:
                # Only process BLE devices
                if row.get('Type') == 'BLE':
                    placemark = ET.SubElement(bt_folder, 'Placemark')
                    
                    # Use SSID if available, otherwise use MAC
                    ssid = row.get('SSID', '').strip()
                    if not ssid:
                        ssid = '(no SSID)'
                    ET.SubElement(placemark, 'name').text = ssid
                    
                    ET.SubElement(placemark, 'open').text = '1'
                    
                    # Get RSSI and determine color
                    rssi = row.get('RSSI', '')
                    signal_strength = "Unknown"
                    
                    try:
                        rssi_val = float(rssi)
                        if rssi_val >= -50:
                            style_url = '#excellentSignal'
                            signal_strength = "Excellent"
                            rssi_stats['excellent'] += 1
                        elif rssi_val >= -65:
                            style_url = '#goodSignal' 
                            signal_strength = "Good"
                            rssi_stats['good'] += 1
                        elif rssi_val >= -80:
                            style_url = '#fairSignal'
                            signal_strength = "Fair"
                            rssi_stats['fair'] += 1
                        else:
                            style_url = '#poorSignal'
                            signal_strength = "Poor"
                            rssi_stats['poor'] += 1
                    except (ValueError, TypeError):
                        style_url = '#unknownSignal'
                        signal_strength = "Unknown"
                        rssi_stats['unknown'] += 1
                    
                    # Create description with signal strength info
                    description_parts = [
                        f"Network ID: {row.get('MAC', '')}",
                        f"SSID: {ssid}",
                        f"Time: {row.get('FirstSeen', '')}",
                        f"Signal: {rssi} dBm ({signal_strength})",
                        f"Accuracy: {row.get('AccuracyMeters', '')}m",
                        f"Type: {row.get('Type', '')}",
                        f"Attributes: {row.get('AuthMode', '')}",
                        f"Location: {row.get('CurrentLatitude', '')}, {row.get('CurrentLongitude', '')}"
                    ]
                    ET.SubElement(placemark, 'description').text = '\n'.join(description_parts)
                    
                    # Use appropriate style based on RSSI
                    ET.SubElement(placemark, 'styleUrl').text = style_url
                    
                    # Create point with coordinates
                    point = ET.SubElement(placemark, 'Point')
                    lat = row.get('CurrentLatitude', '0')
                    lon = row.get('CurrentLongitude', '0')
                    ET.SubElement(point, 'coordinates').text = f"{lon},{lat}"
                    
                    device_count += 1
        
        # Convert to string and pretty print
        rough_string = ET.tostring(kml, encoding='utf-8')
        parsed = minidom.parseString(rough_string)
        pretty_xml = parsed.toprettyxml(indent='    ', encoding='utf-8')
        
        # Write to file
        with open(kml_file_path, 'wb') as f:
            f.write(pretty_xml)
        
        # Print summary
        print(f"✓ Successfully created: {kml_file_path}")
        print(f"✓ Processed {device_count} BLE devices from: {csv_file_path}")
        print("\nSignal Strength Summary:")
        print(f"  Excellent (-50 dBm or better): {rssi_stats['excellent']} devices")
        print(f"  Good (-65 to -51 dBm): {rssi_stats['good']} devices")
        print(f"  Fair (-80 to -66 dBm): {rssi_stats['fair']} devices")
        print(f"  Poor (-81 dBm or worse): {rssi_stats['poor']} devices")
        if rssi_stats['unknown'] > 0:
            print(f"  Unknown RSSI: {rssi_stats['unknown']} devices")
        
    except Exception as e:
        print(f"✗ Error processing file: {e}")
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(
        description='Convert BLE CSV data to KML for Google Earth with RSSI-based color gradient',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python %(prog)s data.csv output.kml
  python %(prog)s /path/to/btoutput5.csv /path/to/my_map.kml

Signal Strength Colors:
  Green:    Excellent signal (-50 dBm or better)
  Yellow:   Good signal (-65 to -51 dBm)  
  Orange:   Fair signal (-80 to -66 dBm)
  Red:      Poor signal (-81 dBm or worse)
        '''
    )
    
    parser.add_argument('input', help='Input CSV file path (required)')
    parser.add_argument('output', help='Output KML file path (required)')
    
    # If no arguments provided, show help
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(1)
    
    args = parser.parse_args()
    
    create_kml_from_csv(args.input, args.output)

if __name__ == "__main__":
    main()