# USBooter

USBooter is a versatile command-line tool for Linux designed to simplify the process of creating bootable USB drives from OS images and running them in a virtual machine. It provides a safe, interactive way to flash `.iso` and `.img.bz2` files and then boot the resulting OS directly from the USB using QEMU.

## Features

- **Multiple Image Formats:** Supports both `.iso` and compressed `.img.bz2` image files.
- **Interactive Drive Selection:** Displays a detailed, numbered list of available drives to prevent accidental flashing of the wrong device.
- **Safe Flashing:** Requires explicit user confirmation before starting a destructive write operation.
- **Live Progress:** Shows a real-time progress bar during the flashing process.
- **On-the-Fly Decompression:** Automatically decompresses `.img.bz2` files in a stream, saving disk space and time.
- **VM Execution:** Uses QEMU to boot the OS from the USB drive in a new window, using the host's CPU and I/O.
- **Initial Boot Mode:** A special flag (`--initial-boot`) for OS installations or first-time setups.
- **Detailed Logging:** All operations are logged to a timestamped file in the `logs/` directory for easy debugging.

## Prerequisites

Before using USBooter, you need to have the following dependencies installed on your system:

- **Python 3:** The script is written in Python 3.
- **`lsblk`:** Used for listing block devices. (Typically pre-installed on most Linux distributions).
- **`dd`:** Used for writing the image to the drive. (Typically pre-installed).
- **`bzip2`:** Required for decompressing `.img.bz2` files.
- **`qemu-system-x86_64`:** Required for the `run` command to virtualize the OS.

You can install QEMU and bzip2 on a Debian-based system (like Ubuntu) with:
```bash
sudo apt-get update
sudo apt-get install qemu-system-x86 bzip2
```

## Usage

All commands require `sudo` because they need direct, low-level access to hardware devices.

### 1. Flashing an Image to a USB Drive

The `flash` command guides you through selecting a drive and writing an image to it.

**Command:**
```bash
sudo python3 usbooter.py flash --image /path/to/your/os_image.iso
```
or for a compressed image:
```bash
sudo python3 usbooter.py flash --image /path/to/your/os_image.img.bz2
```

**Process:**
1. The tool scans for all connected block devices.
2. It displays a numbered list with details for each drive (Vendor, Model, Size, etc.).
3. It prompts you to enter the number of the target drive.
4. As a final safety check, it asks you to type `yes` to confirm the operation.
5. It then proceeds to flash the image, showing a live progress status.

### 2. Running the OS from the USB Drive

The `run` command uses QEMU to boot the operating system that has been flashed onto the USB drive.

**Command:**
```bash
sudo python3 usbooter.py run --drive /dev/sdX
```
- Replace `/dev/sdX` with the device name of your USB drive.

**Initial Boot / Installation:**
If the OS on the drive needs to run through an installation process, use the `--initial-boot` flag. This is just a logical flag and doesn't change the QEMU command, but it's good practice to use it for clarity and future enhancements.
```bash
sudo python3 usbooter.py run --drive /dev/sdX --initial-boot
```

## How It Works

- **Flashing:** The script uses `dd` for the core flashing operation. For `.img.bz2` files, it creates a pipeline where `bzip2 -dc` decompresses the file and streams the output directly to `dd`'s standard input. This is efficient and avoids creating intermediate files.
- **Running:** The script invokes `qemu-system-x86_64`, telling it to use the raw USB device (`/dev/sdX`) as its primary hard disk (`-hda`). This boots the OS in a virtual machine, which appears in a new window on your desktop.

## License

This project is licensed under the MIT License. See the LICENSE file for details.