# main.py
import sys
import os
import api
import ui_helper
import requests
from api import BASE_URL 

class FileTransferCLI:
    def __init__(self):
        self.token = None
        self.username = None

    def run_auth_flow(self):
        ui_helper.clear_screen()
        ui_helper.print_header("File transfer")
        
        # 🌟 UPDATED: Uses arrow choice navigation instead of numeric inputs
        auth_options = ["Sign In to Account", "Create New Account", "Exit Engine"]
        choice = ui_helper.get_arrow_choice(auth_options)
            
        if choice == 3:
            print("\nExiting. Goodbye.")
            sys.exit(0)
            
        print("\n--- ENTER CREDENTIALS ---")
        username = input("Enter Username: ").strip()
        password = input("Enter Password: ").strip()

        if choice == 1:
            self.handle_login(username, password)
        elif choice == 2:
            self.handle_registration_and_auto_login(username, password)

    def handle_login(self, username, password):
        print("\nValidating identity credentials...")
        try:
            res = api.execute_login(username, password)
            if res.status_code == 200:
                self.token = res.json()["access_token"]
                self.username = username
                print(">>> Token acquired successfully!")
            else:
                print(f"\n[ERROR] Login Failed: {res.json().get('detail', 'Auth rejected.')}")
                input("\nPress Enter to retry...")
                self.run_auth_flow()
        except Exception as e:
            print(f"\n[ERROR] Network link broken: {e}")
            input("\nPress Enter to return...")
            self.run_auth_flow()

    def handle_registration_and_auto_login(self, username, password):
        print("\nSending registration request...")
        try:
            res = api.execute_register(username, password)
            if res.status_code in [200, 201]:
                print(">>> Account registered! Automating login handshake...")
                self.handle_login(username, password)
            else:
                print(f"\n[ERROR] Registration Rejected: {res.json().get('detail')}")
                input("\nPress Enter to retry...")
                self.run_auth_flow()
        except Exception as e:
            print(f"\n[ERROR] Network link broken: {e}")
            input("\nPress Enter to return...")
            self.run_auth_flow()

    def run_dashboard(self):
        while True:
            ui_helper.clear_screen()
            ui_helper.print_header(f"Dashboard: {self.username}")
            
            # 🌟 UPDATED: Uses arrow choice navigation instead of numeric inputs
            dash_options = ["Make Transfer", "View Inbox", "View Outbox", "Logout / Sever Session"]
            choice = ui_helper.get_arrow_choice(dash_options)

            if choice == 1:
                self.action_make_transfer()
            elif choice == 2:
                self.action_view_inbox()
            elif choice == 3:
                self.action_view_outbox()
            elif choice == 4:
                self.token = None
                self.username = None
                break

    def action_make_transfer(self):
        ui_helper.clear_screen()
        ui_helper.print_header("Initiate Transfer")
        
        target_user = input("\nInput recipient's username: ").strip()
        file_path = input("Input file path (or drag file here): ").strip('"\' ')
        message = input("Note: ").strip() # 🌟 PRESERVED: Your custom message note input field
        
        if not os.path.exists(file_path) or os.path.isdir(file_path):
            print("\n[ERROR] Target missing or path is a directory.")
            input("\nPress Enter to go back...")
            return

        filename = os.path.basename(file_path)
        filesize = os.path.getsize(file_path)
        
        print("\nRequesting cloud signature ticket from backend...")
        try:
            res = api.initiate_transfer(self.token, target_user, filename, filesize, message)
            
            if res.status_code in [200, 201]:
                response_data = res.json()
                upload_url = response_data["url"]
                transfer_id = response_data.get("public_id") 
                
                print(">>> Streaming binary file segments directly to AWS S3...")
                s3_res = api.stream_to_s3(upload_url, file_path)
                
                if s3_res.status_code == 200:
                    print(f"\n[SUCCESS] Direct cloud streaming complete.")
                    print("Registering completion authorization token with backend engine...")
                    
                    # 🌟 FIRE THE COMPLETION PATCH REQUEST HERE
                    patch_res = api.complete_transfer(self.token, transfer_id)
                    
                    if patch_res.status_code in [200, 204]:
                        print(">>> Database sync successful. Pipeline locked.")
                    else:
                        print(f"\n[WARNING] Cloud sync tracking mismatch ({patch_res.status_code}): {patch_res.json().get('detail')}")
                else:
                    print(f"\n[ERROR] Cloud bucket rejected file. HTTP {s3_res.status_code}")
            else:
                print(f"\n[ERROR] Transfer rejected ({res.status_code}): {res.json().get('detail')}")
                
        except Exception as e:
            print(f"\n[ERROR] Process failed: {e}")
            
        input("\nPress Enter to return to main menu...")



    # Inside main.py -> action_view_inbox

    def action_view_inbox(self):
        ui_helper.clear_screen()
        ui_helper.print_header("Inbox Database Log")
        print("\nFetching inbox records...")
        
        try:
            res = api.get_inbox(self.token)
            if res.status_code != 200:
                print(f"\n[ERROR] Request rejected: {res.json().get('detail')}")
                input("\nPress Enter to return to main menu...")
                return

            items = res.json()
            if not isinstance(items, list) or not items:
                print("\n[LOG] No incoming packages found in your repository box.")
                input("\nPress Enter to return to main menu...")
                return

            ui_helper.clear_screen()
            ui_helper.print_header("Interactive Inbox Navigator")
            
            chosen_record = ui_helper.select_inbox_record(items)
            if chosen_record is None:
                return

            ui_helper.clear_screen()
            ui_helper.print_header("Executing Cloud Downstream")
            
            # Use public_id as safe local filename framework or try parsing from message note
            local_filename = f"downloaded_{chosen_record['public_id']}.bin"
            print(f"\nTarget Asset ID: {chosen_record['public_id']}")
            print("Requesting secured cloud read access signature from server...")
            
            download_ticket_res = requests.get(
                f"{BASE_URL}/download-transfer/{chosen_record["public_id"]}",  
                headers={"Authorization": f"Bearer {self.token}"}
            )
            
            if download_ticket_res.status_code == 200:
                download_url = download_ticket_res.json()["url"]
                
                target_save_folder = os.path.expanduser("~/Downloads")
                if not os.path.exists(target_save_folder):
                    target_save_folder = "."
                
                local_destination_path = os.path.join(target_save_folder, local_filename)
                print(">>> Streaming binary segments straight from AWS S3 cloud buckets...")
                
                with api.stream_download_from_cloud(download_url) as s3_stream:
                    if s3_stream.status_code == 200:
                        with open(local_destination_path, "wb") as f:
                            for chunk in s3_stream.iter_content(chunk_size=8192):
                                if chunk:
                                    f.write(chunk)
                        print(f"\n[SUCCESS] Content completely sync'd locally!")
                        print(f"File stored at: {os.path.abspath(local_destination_path)}")
                    else:
                        print(f"\n[ERROR] Cloud download rejected. Cloud Status: {s3_stream.status_code}")
            else:
                print(f"\n[ERROR] Backend rejected signature issue: {download_ticket_res.json().get('detail')}")
                
        except Exception as e:
            print(f"\n[ERROR] Connection broken: {e}")
            
        input("\nPress Enter to return to dashboard menu...")

    def action_view_outbox(self):
        ui_helper.clear_screen()
        ui_helper.print_header("Outbox Database Log")
        print("\nFetching outbox records...")
        try:
            res = api.get_outbox(self.token)
            if res.status_code == 200:
                items = res.json() 
                if not items or not isinstance(items, list):
                    print("\n[LOG] No outgoing tracking histories found.")
                for item in items:
                    recipient_obj = item.get('recipient') or {}
                    recipient_name = recipient_obj.get('username') if isinstance(recipient_obj, dict) else "Unknown"
                    print(f" -> To: {recipient_name} | ID Reference: {item['public_id']}")
            else:
                print(f"\n[ERROR] Request rejected: {res.json().get('detail')}")
        except Exception as e:
            print(f"\n[ERROR] Connection broken: {e}")
            
        input("\nPress Enter to return to main menu...")

if __name__ == "__main__":
    cli = FileTransferCLI()
    while True:
        if not cli.token:
            cli.run_auth_flow()
        else:
            cli.run_dashboard()