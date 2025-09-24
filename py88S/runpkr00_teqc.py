#!/usr/bin/env python
"""
runpkr00_teqc.py
Written by Tyler Sutterley (12/2023)
"""
import re
import json
import logging
import pathlib
import argparse
import datetime
import traceback
import subprocess

# PURPOSE: run runpkr00 and teqc on Trimble files
def runpkr00_teqc(infile, **kwargs):
    """
    Run runpkr00 and teqc for an input Trimble file

    Parameters
    ----------
    infile: pathlib.Path
        input Trimble *.T00 file
    kwargs: dict
        Keyword arguments to pass to teqc functions
    """
    # full path to input Trimble file
    infile = pathlib.Path(infile).expanduser().absolute()
    # run runpkr00 with input file
    runpkr00(infile)
    # run teqc for metadata, RINEX and quality control files
    teqc_meta(infile, **kwargs)
    kwargs.update(get_trimble_file_year(infile))
    kwargs.update(parse_teqc_metadata(infile))
    teqc_rinex(infile, **kwargs)
    teqc_qc(infile, **kwargs)

# PURPOSE: run runpkr00 to merge Trimble files into single
# run teqc on merged file
def multi_runpkr00_teqc(infile, outfile, **kwargs):
    """
    Run runpkr00 and teqc for a series of Trimble files
    concatenating into a single merged file

    Parameters
    ----------
    infile: list
        input Trimble *.T00 files
    outfile: pathlib.Path or None
        output Trimble .dat file
    kwargs: dict
        Keyword arguments to pass to teqc functions
    """
    # use the default merged filename
    if not outfile:
        outfile = default_merged_trimble_file(infile[0])
    # output concatentated file
    outfile = pathlib.Path(outfile).expanduser().absolute()
    # create output directory if currently non-existent
    outfile.parent.mkdir(parents=True, exist_ok=True)
    # index file with Trimble files
    trimble_index = outfile.with_suffix('.index')
    with trimble_index.open('w', encoding='utf-8') as fout:
        [print(f, file=fout) for f in infile]
    # run runpkr00 with index file
    runpkr00(f'@{trimble_index}', outfile=outfile)
    # run teqc for metadata, RINEX and quality control files
    teqc_meta(outfile, **kwargs)
    kwargs.update(get_trimble_file_year(infile[0]))
    kwargs.update(parse_teqc_metadata(outfile))
    teqc_rinex(outfile, **kwargs)
    teqc_qc(outfile, **kwargs)
    # remove the Trimble file index
    trimble_index.unlink()

# PURPOSE: run runpkr00 to create .dat files
def runpkr00(infile, outfile=None, args=['-g', '-d']):
    """run runpkr00 to convert a Trimble file into
    a Trimble .dat file

    Parameters
    ----------
    infile: pathlib.Path
        input Trimble *.T00 file or index file
    outfile: pathlib.Path or None
        output Trimble .dat file
    args: list
        command line arguments for runpkr00
    """
    # run in verbose mode if DEBUG
    loglevel = logging.root.manager.root.level
    args.append('-v') if (loglevel < 20) else None
    cmd = ['runpkr00', *args, str(infile)]
    cmd.append(str(outfile)) if outfile else None
    logging.info(' '.join(cmd))
    subprocess.run(cmd)

# PURPOSE: run teqc for a specific command and pipe to output
def teqc(args=[], stdout=subprocess.PIPE, stderr=None):
    """run teqc for a specific command and pipe to output

    Parameters
    ----------
    args: list
        command line arguments for teqc
    stdout: obj or NoneType
        file-like object for standard output from teqc
    stderr: obj or NoneType
        file-like object for standard error from teqc
    """
    cmd = ['teqc', *args]
    logging.info(' '.join(cmd))
    subprocess.run(cmd, stdout=stdout, stderr=stderr)

# PURPOSE: run teqc to get metadata for file
def teqc_meta(infile, **kwargs):
    """run teqc to get metadata for a Trimble file

    Parameters
    ----------
    infile: pathlib.Path
        input Trimble .dat format file
    week: str or int
        GPS week for Trimble file
    dat: str
        suffix for input .dat format file
    meta: str
        suffix for output metadata file
    kwargs: dict
        Keyword arguments for files and teqc arguments
    """
    # default suffixes for files
    kwargs.setdefault('dat', '.dat')
    kwargs.setdefault('meta', '.meta')
    # set filenames
    datfile = infile.with_suffix(kwargs['dat'])
    metafile = infile.with_suffix(kwargs['meta'])
    # build arguments for teqc
    args = []
    # run in quiet mode if CRITICAL
    loglevel = logging.root.manager.root.level
    args.append('+quiet') if (loglevel > 40) else None
    # adjust GPS week manually
    if kwargs['week']:
        args.extend(['-week', str(kwargs['week'])])
    args.extend(['-tr', 'd', '+meta'])
    args.extend([str(datfile)])
    # write standard output to metadata file
    with metafile.open('w') as f1:
        teqc(args, stdout=f1, stderr=subprocess.PIPE)

# PURPOSE: run teqc to create RINEX nav and obs files
def teqc_rinex(infile, **kwargs):
    """run teqc to create RINEX nav and obs files

    Parameters
    ----------
    infile: pathlib.Path
        input Trimble .dat format file
    week: str or int
        GPS week for Trimble file
    dat: str
        suffix for input .dat format file
    nav: str
        suffix for output RINEX navigation file
    obs: str
        suffix for output RINEX observation file
    kwargs: dict
        Keyword arguments for files and teqc arguments
    """
    # default suffixes for files
    kwargs.setdefault('dat', '.dat')
    kwargs.setdefault('nav', '.nav')
    kwargs.setdefault('obs', '.obs')
    # set filenames
    datfile = infile.with_suffix(kwargs['dat'])
    navfile = infile.with_suffix(kwargs['nav'])
    obsfile = infile.with_suffix(kwargs['obs'])
    # build arguments for teqc
    args = []
    # run in quiet mode if CRITICAL
    # output warnings to stderr if DEBUG
    loglevel = logging.root.manager.root.level
    args.append('+quiet') if (loglevel > 40) else None
    args.append('+warn') if (loglevel < 20) else None
    # adjust GPS week manually
    if kwargs['week']:
        args.extend(['-week', str(kwargs['week'])])
    args.extend(['-tr', 'd', '+nav'])
    args.extend([str(navfile), str(datfile)])
    # write standard output to observation file
    with obsfile.open('w') as fid:
        teqc(args, stdout=fid)

# PURPOSE: run teqc to create quality control files
def teqc_qc(infile, **kwargs):
    """run teqc to create quality control files

    Parameters
    ----------
    infile: pathlib.Path
        input Trimble .dat format file
    week: str or int
        GPS week for Trimble file
    nav: str
        suffix for input RINEX navigation file
    obs: str
        suffix for input RINEX observation file
    qc: str
        suffix for output quality control file
    kwargs: dict
        Keyword arguments for files and teqc arguments
    """
    # default suffixes for files
    kwargs.setdefault('nav', '.nav')
    kwargs.setdefault('obs', '.obs')
    kwargs.setdefault('qc', '.qc')
    # set filenames
    navfile = infile.with_suffix(kwargs['nav'])
    obsfile = infile.with_suffix(kwargs['obs'])
    qcfile = infile.with_suffix(kwargs['qc'])
    # build arguments for teqc
    args = []
    # run in quiet mode if CRITICAL
    # output warnings to stderr if DEBUG
    loglevel = logging.root.manager.root.level
    args.append('+quiet') if (loglevel > 40) else None
    args.append('+warn') if (loglevel < 20) else None
    # adjust GPS week manually
    if kwargs['week']:
        args.extend(['-week', str(kwargs['week'])])
    args.extend(['+qc', '+rep', '-nav'])
    args.extend([str(navfile), str(obsfile)])
    # write standard output to quality check file
    with qcfile.open('w') as fid:
        teqc(args, stdout=fid)

# PURPOSE: get the acquisition year of the Trimble file
# by parsing the filename
def get_trimble_file_year(infile, **kwargs):
    """Extract the acquisition year from the Trimble filename

    Parameters
    ----------
    infile: pathlib.Path
        input Trimble *.T00 file
    kwargs: dict
        Keyword arguments to pass to teqc functions
    """
    regex_pattern = r'\w{4}(\d{4})\d{2}\d{2}\d{4}\w+'
    rx = re.compile(regex_pattern, re.VERBOSE)
    # suffix for year
    if rx.match(infile.stem):
        year, = rx.findall(infile.stem)
        YY = str(int(year) % 100)
        kwargs['nav'] = f'.{YY}n'
        kwargs['obs'] = f'.{YY}o'
    return kwargs

# PURPOSE: create the default merged filename
def default_merged_trimble_file(infile):
    """Create the default merged filename for runpkr00

    Parameters
    ----------
    infile: pathlib.Path
        input Trimble *.T00 file
    """
    regex_pattern = r'(\w{4}\d{4}\d{2}\d{2})\d{4}\w+'
    rx = re.compile(regex_pattern, re.VERBOSE)
    # extract station, year, month and day
    if rx.match(infile.stem):
        stem, = rx.findall(infile.stem)
        outfile = infile.with_name(f'{stem}.dat')
    else:
        outfile = infile.with_name('merged.dat')
    return outfile

# PURPOSE: get the acquisition year and GPS week
# by parsing the teqc metadata file
def parse_teqc_metadata(infile, **kwargs):
    """Parse the metadata file to get the
        acquisition year and GPS week

    Parameters
    ----------
    infile: pathlib.Path
        input Trimble .dat format file
    meta: str
        suffix for input metadata file
    json: str
        suffix for output JSON-reformatted metadata file
    kwargs: dict
        Keyword arguments to pass to teqc functions
    """
    # default suffixes for files
    kwargs.setdefault('meta', '.meta')
    kwargs.setdefault('json', '.json')
    # set filenames
    metafile = infile.with_suffix(kwargs['meta'])
    jsonfile = infile.with_suffix(kwargs['json'])
    # read the metadata file
    with metafile.open('r', encoding='utf-8') as fid:
        file_contents = fid.readlines()
    # extract metadata
    metadata = {}
    for line in file_contents:
        key, var = line.split(':', maxsplit=1)
        # convert metadata to data type
        if re.match(r'([+-]?\d+\.\d+)$', var.strip()):
            # convert float values
            metadata[key.strip()] = float(var.strip())
        elif (re.match(r'([+-]?\d+)$', var.strip()) and not
                re.search(r'(ID|code)', key)):
            # convert integer values
            metadata[key.strip()] = int(var.strip())
        elif re.search(r'(type)', key):
            # convert antenna and receiver types to list
            metadata[key.strip()] = var.strip().split()
        elif (key.strip() == 'filename'):
            # strip filename to basename
            metadata[key.strip()] = pathlib.Path(var.strip()).name
        else:
            # all others keep as strings
            metadata[key.strip()] = var.strip()
    # extract the starting date from the metadata
    try:
        start_date = metadata['start date & time']
        fmt = r'%Y-%m-%d %H:%M:%S.%f'
        d = datetime.datetime.strptime(start_date, fmt)
    except (KeyError, ValueError) as exc:
        logging.debug(traceback.format_exception(exc))
        pass
    else:
        # 2-digit representation for year
        YY = str(d.year % 100)
        # day of year of observation
        DDD = str(d.timetuple().tm_yday).zfill(3)
        # suffix for nav and obs files
        kwargs['nav'] = f'.{YY}n'
        kwargs['obs'] = f'.{YY}o'
        # GPS week option as year and DofY
        kwargs['week'] = f'{d.year:4d}:{DDD}'
    # rewrite the metadata to JSON format
    # using pretty print formatting
    with jsonfile.open('w', encoding='utf-8') as fid:
        json.dump(metadata, fid, indent='\t')
    # delete the original metadata file
    metafile.unlink()
    return kwargs

# PURPOSE: create argument parser
def arguments():
    parser = argparse.ArgumentParser(
        description="""Runs base processing on Trimble
            files for quality control
            """
    )
    # command line options
    parser.add_argument('infile',
        type=pathlib.Path, nargs='+',
        help='Input file')
    # GPS week
    parser.add_argument('--week', '-W',
        type=int,
        help='Adjust week option for teqc')
    # concatenate Trimble files to single
    parser.add_argument('--concatenate', '-C',
        default=False, action='store_true',
        help='Concatenate the Trimble files')
    # output file for concatenated files
    parser.add_argument('--output-file', '-O',
        type=pathlib.Path,
        help='Output concatenated file')
    # print information about each output file
    parser.add_argument('--verbose', '-V',
        action='count', default=0,
        help='Verbose output of processing run')
    # return the parser
    return parser

# program that calls the individual functions
def main():
    # Read the system arguments listed after the program
    parser = arguments()
    args, _ = parser.parse_known_args()

    # create logger
    loglevels = [logging.CRITICAL, logging.INFO, logging.DEBUG]
    logging.basicConfig(level=loglevels[args.verbose])

    if args.concatenate:
        # run program concatenating the files
        multi_runpkr00_teqc(args.infile, args.output_file,
            week=args.week)
    else:
        # run program iterating over single files
        [runpkr00_teqc(f, week=args.week) for f in args.infile]

# run main program
if __name__ == '__main__':
    main()
