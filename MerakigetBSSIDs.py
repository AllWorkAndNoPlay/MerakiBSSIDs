import os
import csv
import sys
import meraki

def main():
    # 1. Retrieve the Meraki API Key from the environment variable
    api_key = os.getenv('MERAKI_DASHBOARD_API_KEY')
    
    if not api_key:
        print("[-] Error: 'MERAKI_DASHBOARD_API_KEY' environment variable not found.")
        print("[-] Please ensure your virtual environment is active and the variable is set.")
        sys.exit(1)

    # Initialize the Meraki Dashboard API session
    # suppress_logging=True keeps the terminal clean from API request logs
    dashboard = meraki.DashboardAPI(api_key, suppress_logging=True)

    try:
        # 2. Get all Organizations available to the API Key
        print("[+] Fetching available organizations...")
        organizations = dashboard.organizations.getOrganizations()
        
        if not organizations:
            print("[-] No organizations found for this API key.")
            return

        print("\n--- Available Organizations ---")
        for idx, org in enumerate(organizations):
            print(f"[{idx}] {org['name']} (ID: {org['id']})")
        
        # Prompt user to select an organization
        while True:
            try:
                org_choice = int(input("\nSelect an organization number: "))
                if 0 <= org_choice < len(organizations):
                    selected_org = organizations[org_choice]
                    break
                print("[-] Invalid selection. Choose a number from the list.")
            except ValueError:
                print("[-] Please enter a valid integer.")
        
        org_id = selected_org['id']
        print(f"[+] Selected Organization: {selected_org['name']}")

        # 3. Get all available networks for the selected Organization
        print("\n[+] Fetching networks for this organization...")
        networks = dashboard.organizations.getOrganizationNetworks(org_id)
        
        if not networks:
            print("[-] No networks found in this organization.")
            return

        print("\n--- Available Networks ---")
        for idx, net in enumerate(networks):
            product_types = ", ".join(net.get('productTypes', []))
            print(f"[{idx}] {net['name']} (ID: {net['id']}) [Products: {product_types}]")
        
        # Prompt user to select a network
        while True:
            try:
                net_choice = int(input("\nSelect a network number: "))
                if 0 <= net_choice < len(networks):
                    selected_net = networks[net_choice]
                    break
                print("[-] Invalid selection. Choose a number from the list.")
            except ValueError:
                print("[-] Please enter a valid integer.")
        
        net_id = selected_net['id']
        print(f"[+] Selected Network: {selected_net['name']}")

        # 4. Fetch general device details to safely capture MAC, Notes, and Tags
        print("\n[+] Fetching hardware inventories (MAC, Notes, Tags)...")
        network_devices = dashboard.networks.getNetworkDevices(net_id)
        
        # Map device metadata by serial number for quick dictionary lookups later
        device_metadata_map = {}
        for dev in network_devices:
            serial = dev.get('serial')
            if serial:
                tags = dev.get('tags', [])
                device_metadata_map[serial] = {
                    'mac': dev.get('mac', ''),
                    'notes': dev.get('notes', ''),
                    'tags': ", ".join(tags) if isinstance(tags, list) else str(tags)
                }

        # 5. Fetch wireless details (SSIDs and BSSIDs) for the selected network
        print("[+] Querying wireless SSID/BSSID statuses by device...")
        wireless_statuses = dashboard.wireless.getOrganizationWirelessSsidsStatusesByDevice(
            org_id, 
            networkIds=[net_id], 
            total_pages='all'
        )

        # Handle formatting variations across endpoint SDK responses safely
        if isinstance(wireless_statuses, dict) and 'items' in wireless_statuses:
            ap_list = wireless_statuses['items']
        elif isinstance(wireless_statuses, list):
            ap_list = wireless_statuses
        else:
            ap_list = []

        if not ap_list:
            print("[-] No wireless data or access points found on this network.")
            return

        # 6. Parse results and write them directly into the CSV file
        csv_filename = f"meraki_ap_bssids_{net_id}.csv"
        print(f"[+] Compiling data and exporting to {csv_filename}...")

        with open(csv_filename, mode='w', newline='', encoding='utf-8') as csv_file:
            writer = csv.writer(csv_file)
            # Define header row match matching user's specification
            writer.writerow(['Name', 'MAC', 'Serial', 'BSSID', 'NOTE', 'TAGS'])

            for ap in ap_list:
                ap_name = ap.get('name', 'Unnamed AP')
                serial = ap.get('serial', '')
                
                # Fetch cross-referenced data from our local dictionary map
                meta = device_metadata_map.get(serial, {})
                mac = meta.get('mac', '')
                note = meta.get('notes', '')
                tags = meta.get('tags', '')

                # Extract basicServiceSets (BSSIDs)
                bss_sets = ap.get('basicServiceSets', [])
                for bss in bss_sets:
                    bssid = bss.get('bssid', '')
                    # Write out a unique row per BSSID instance
                    writer.writerow([ap_name, mac, serial, bssid, note, tags])

        print(f"[+] Done! Successfully exported all data to {csv_filename}")

    except meraki.APIError as e:
        print(f"[-] Meraki API Error occurred: {e}")
    except Exception as e:
        print(f"[-] An unexpected error occurred: {e}")

if __name__ == '__main__':
    main()