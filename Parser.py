#!/usr/bin/env python3
"""
Marauder to WiGLE Bluetooth Converter
Converts ESP32 Marauder Bluetooth log files to WiGLE CSV format
"""

import re
import sys
import argparse
from datetime import datetime

def convert_marauder_to_wigle(input_file, output_file):
    """
    Convert Marauder Bluetooth log to WiGLE CSV format
    """
    
    # WiGLE header
    wigle_header = """WigleWifi-1.4,appRelease=v1.6.2,model=ESP32 Marauder,release=v1.6.2,device=ESP32 Marauder,display=SPI TFT,board=ESP32 Marauder,brand=JustCallMeKoko
MAC,SSID,AuthMode,FirstSeen,Channel,RSSI,CurrentLatitude,CurrentLongitude,AltitudeMeters,AccuracyMeters,Type"""
    
    try:
        with open(input_file, 'r', encoding='utf-8', errors='ignore') as infile, \
             open(output_file, 'w', encoding='utf-8') as outfile:
            
            # Write WiGLE header
            outfile.write(wigle_header + '\n')
            
            converted_count = 0
            skipped_count = 0
            
            for line_num, line in enumerate(infile, 1):
                line = line.strip()
                
                # Skip empty lines and comment lines
                if not line or line.startswith('#') or line.startswith('Starting BT Wardrive') or line.startswith('Started BLE Scan'):
                    continue
                
                # Skip error lines and non-device lines
                if 'Could not parse json' in line or 'assert failed' in line or 'Backtrace:' in line:
                    continue
                
                # Skip system messages
                if any(msg in line for msg in ['ESP-IDF version', 'Shutting down', 'Successfully set', 'Failed to mount', 'GPS Attached', 'CLI Ready']):
                    continue
                
                # Skip ASCII art and other non-data lines
                if line.startswith('@@@@') or line.startswith('ESP32 Marauder') or line.startswith('By:'):
                    continue
                
                # Process device lines
                if line.startswith('Device: ') or line.startswith('> Device: '):
                    # Remove "Device: " or "> Device: " prefix
                    if line.startswith('> Device: '):
                        device_line = line[10:]  # Remove "> Device: "
                    else:
                        device_line = line[8:]   # Remove "Device: "
                    
                    # Parse the device data
                    if process_device_line(device_line, outfile):
                        converted_count += 1
                    else:
                        skipped_count += 1
                        print(f"Warning: Could not parse line {line_num}: {line[:100]}...")
            
            print(f"Conversion complete!")
            print(f"Successfully converted: {converted_count} devices")
            print(f"Skipped: {skipped_count} lines")
            print(f"Output file: {output_file}")
            
    except FileNotFoundError:
        print(f"Error: Input file '{input_file}' not found.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

def process_device_line(device_line, outfile):
    """
    Process a single device line and write to output file in WiGLE format
    """
    try:
        # Split the line by commas
        parts = device_line.split(',')
        
        if len(parts) < 10:
            return False
        
        # Extract MAC address from the first part
        # The format is usually "MAC_OR_NAME MAC" or just "MAC"
        first_part = parts[0].strip()
        
        # Try to extract MAC address (look for XX:XX:XX:XX:XX:XX pattern)
        mac_match = re.search(r'([0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2})', first_part)
        if mac_match:
            mac = mac_match.group(1)
            # Extract device name (everything before the MAC)
            device_name = first_part.replace(mac, '').strip()
            # Clean up device name - remove any duplicate MAC patterns
            device_name = re.sub(r'[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}', '', device_name).strip()
        else:
            # If no MAC pattern found, use the entire first part as device name and try to extract MAC from elsewhere
            device_name = first_part
            mac = "00:00:00:00:00:00"  # Default fallback
        
        # Extract other fields
        auth_mode = parts[2].strip() if len(parts) > 2 else ""
        first_seen = parts[3].strip() if len(parts) > 3 else ""
        channel = parts[4].strip() if len(parts) > 4 else "0"
        rssi = parts[5].strip() if len(parts) > 5 else "0"
        latitude = parts[6].strip() if len(parts) > 6 else "0"
        longitude = parts[7].strip() if len(parts) > 7 else "0"
        altitude = parts[8].strip() if len(parts) > 8 else "0"
        accuracy = parts[9].strip() if len(parts) > 9 else "0"
        device_type = parts[10].strip() if len(parts) > 10 else "BLE"
        
        # Format the WiGLE line
        wigle_line = f"{mac},{device_name},{auth_mode},{first_seen},{channel},{rssi},{latitude},{longitude},{altitude},{accuracy},{device_type}"
        
        # Write to output file
        outfile.write(wigle_line + '\n')
        return True
        
    except Exception as e:
        print(f"Error processing device line: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Convert Marauder Bluetooth logs to WiGLE CSV format')
    parser.add_argument('input_file', help='Input Marauder log file')
    parser.add_argument('output_file', help='Output WiGLE CSV file')
    
    args = parser.parse_args()
    
    print(f"Converting {args.input_file} to {args.output_file}...")
    convert_marauder_to_wigle(args.input_file, args.output_file)

if __name__ == "__main__":
    main()