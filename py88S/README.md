# GPS Setup for 88S Traverse

## Copying Trimble Files

Set network address to static IP
- Settings -> Network and Internet -> Ethernet -> Click on Ethernet -> IP Settings
    * Manual
    * IPv4
        - IP address: `192.168.1.3`
        - Subnet Length (for `255.255.255.0`): `24`
        - Gateway: `192.168.1.1`

Trimble IP address: `192.168.1.2`

Copy Trimble files (`*.T00`) from GPS unit to local with `FileZilla` or `ftp`

## Converting Trimble Files

run runpkr00 on Trimble `*.T00` files
in windows subsystem for Linux (`wsl`)
- `Terminal`
- `wsl` 
- `runpkr00 -g -d -v file.T00`

## Creating Quality Control Files

Concatenate from individual `*.T00` files into single file
- `cat *.T00 > merged.T00`

run `TrimbleToRINEX` on `*.T00` files to convert to RINEX nav and obs files
- File -> Open (can select multiple `*.T00` files)
- File -> Convert

run `teqc` on `nav` and `obs` files.
in windows subsystem for Linux (`wsl`)
- `Terminal`
- `wsl` 
- `teqc +qc +rep -nav 20200108.20n 20200108.20o > 20200108.qc`

## Python Program

in windows subsystem for Linux (wsl)
- `Terminal`
- `wsl`
- `python runpkr00_teqc.py --output-file 08/88S220200108.dat -V -C 08/*.T00`

if getting GPS week errors: can manually set
- `python runpkr00_teqc.py --week 2087 --output-file 08/88S220200108.dat -V -C 08/*.T00`
