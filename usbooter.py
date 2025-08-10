
import argparse
import subprocess
import logging
import sys
import os
import json
from datetime import datetime

# --- Configuration ---
LOG_DIR = os.path.join(os.path.dirname(__file__), 'logs')
LOG_FILE = os.path.join(LOG_DIR, f'usbooter_{datetime.now().strftime("%Y-%m-%d_%H-%M-%S")}.log')

# --- Logging Setup ---
def setup_logging():
    """Sets up the logging configuration."""
    os.makedirs(LOG_DIR, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(LOG_FILE),
            logging.StreamHandler(sys.stdout)
        ]
    )

# --- Helper Functions ---
def check_root():
    """Checks if the script is running as root and exits if not."""
    if os.geteuid() != 0:
        logging.error("This operation requires root privileges. Please run with sudo.")
        sys.exit(1)

def check_qemu():
    """Checks if QEMU is installed."""
    try:
        subprocess.run(['qemu-system-x86_64', '--version'], check=True, capture_output=True)
        logging.info("QEMU is installed.")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        logging.error("QEMU not found. Please install it to run the OS from USB.")
        logging.info("On Debian/Ubuntu, you can install it with: sudo apt-get install qemu-system-x86")
        return False

def list_drives():
    """Lists available block devices using lsblk with JSON output."""
    try:
        result = subprocess.run(
            ['lsblk', '-d', '-o', 'NAME,SIZE,MODEL,VENDOR,SERIAL,TRAN', '--json'],
            check=True, capture_output=True, text=True
        )
        drives = json.loads(result.stdout).get('blockdevices', [])
        # Filter out loop devices
        return [d for d in drives if not d.get('name', '').startswith('loop')]
    except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError) as e:
        logging.error(f"Could not list drives: {e}")
        return []

# --- Core Functions ---
def flash_image(image_path):
    """Flashes an image file to a user-selected drive."""
    check_root()
    if not os.path.exists(image_path):
        logging.error(f"Image file not found at: {image_path}")
        return

    logging.info("Discovering available drives...")
    drives = list_drives()

    if not drives:
        logging.error("No suitable drives found. Please ensure a USB drive is connected.")
        return

    print("\n--- Select a Drive to Flash ---")
    for i, drive in enumerate(drives):
        details = (
            f"{drive.get('vendor', 'N/A'):<10} "
            f"{drive.get('model', 'N/A'):<20} "
            f"({drive.get('size', 'N/A')}) "
            f"[{drive.get('tran', 'N/A')}] "
            f"({drive.get('name')})"
        )
        print(f"[{i+1}] {details}")
    print("---------------------------------")

    try:
        choice = input("Enter the number of the drive you want to flash: ")
        drive_index = int(choice) - 1
        if not 0 <= drive_index < len(drives):
            raise ValueError()
        
        selected_drive = drives[drive_index]
        drive = f"/dev/{selected_drive['name']}"

    except (ValueError, IndexError):
        logging.error("Invalid selection. Please run the command again.")
        return

    logging.info(f"You have selected: {drive} ({selected_drive.get('model', 'N/A')})")
    
    confirm = input(f"\n*** WARNING ***\nThis will ERASE ALL DATA on {drive}.\nAre you absolutely sure you want to proceed? Type 'yes' to confirm: ")
    if confirm.lower() != 'yes':
        logging.info("Flash operation cancelled by user.")
        return

    logging.info(f"Flashing '{image_path}' to '{drive}'. This may take a while...")
    
    try:
        if image_path.endswith('.iso'):
            command = ['dd', f'if={image_path}', f'of={drive}', 'bs=4M', 'status=progress', 'oflag=sync']
            process = subprocess.Popen(command, stderr=subprocess.PIPE, text=True)
        elif image_path.endswith('.img.bz2'):
            bzip2_proc = subprocess.Popen(['bzip2', '-dc', image_path], stdout=subprocess.PIPE)
            process = subprocess.Popen(
                ['dd', f'of={drive}', 'bs=4M', 'status=progress', 'oflag=sync'],
                stdin=bzip2_proc.stdout,
                stderr=subprocess.PIPE,
                text=True
            )
            bzip2_proc.stdout.close() # Allow bzip2_proc to receive a SIGPIPE if process exits. 
        else:
            logging.error(f"Unsupported file type: {image_path}. Please use .iso or .img.bz2")
            return

        while True:
            line = process.stderr.readline()
            if not line:
                break
            print(line.strip(), end='\r')
        
        process.wait()
        print()
        
        if process.returncode == 0:
            logging.info("Flashing completed successfully.")
        else:
            logging.error(f"dd command failed with exit code {process.returncode}.")

    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        logging.error(f"An error occurred during flashing: {e}")
    except KeyboardInterrupt:
        logging.warning("\nFlash operation interrupted by user.")


def run_os(drive, initial_boot):
    """Runs the OS from the specified drive using QEMU."""
    check_root()
    if not check_qemu():
        return

    logging.info(f"Booting from {drive}...")
    if initial_boot:
        logging.info("Initial boot mode enabled.")

    try:
        qemu_command = [
            'qemu-system-x86_64',
            '-m', '2048',
            '-hda', drive,
            '-vga', 'virtio',
            '-display', 'gtk,gl=on',
            '-usb',
            '-device', 'usb-tablet'
        ]
        
        logging.info(f"Executing QEMU command: {' '.join(qemu_command)}")
        subprocess.run(qemu_command, check=True)

    except subprocess.CalledProcessError as e:
        logging.error(f"QEMU exited with an error: {e}")
    except FileNotFoundError:
        logging.error("qemu-system-x86_64 not found. Is QEMU installed and in your PATH?")
    except KeyboardInterrupt:
        logging.info("\nQEMU session terminated by user.")


# --- Main Execution ---
def main():
    """Main function to parse arguments and execute commands."""
    setup_logging()
    
    parser = argparse.ArgumentParser(
        description="A tool to flash ISOs and run them from USB drives.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    subparsers = parser.add_subparsers(dest='command', required=True)

    # --- Flash Command ---
    flash_parser = subparsers.add_parser('flash', help='Flash an image file (.iso, .img.bz2) to a USB drive.')
    flash_parser.add_argument('--image', required=True, help='Path to the .iso or .img.bz2 file.')

    # --- Run Command ---
    run_parser = subparsers.add_parser('run', help='Run an OS from a USB drive using QEMU.')
    run_parser.add_argument('--drive', required=True, help='The USB drive device to boot from (e.g., /dev/sdX).')
    run_parser.add_argument('--initial-boot', action='store_true', help='Enable initial boot/setup mode.')

    args = parser.parse_args()

    if args.command == 'flash':
        flash_image(args.image)
    elif args.command == 'run':
        run_os(args.drive, args.initial_boot)

if __name__ == "__main__":
    main()
