"""Kopiert nur eindeutig benannte WAV-Dateien. Die Quelle bleibt unverändert."""
import csv,sys,unicodedata,wave
from collections import defaultdict
from pathlib import Path
from shutil import copyfileobj

def key(text):
    return ''.join(c for c in unicodedata.normalize('NFC',text.casefold()) if c.isalnum())

def prepare(folder,source):
    match=defaultdict(list)
    for f in source.rglob('*'):
        if f.is_file() and f.suffix.casefold()=='.wav':
            match[key(f.stem)].append(f)
    with (folder/'Zuordnung.tsv').open(encoding='utf-8-sig') as file:
        for record in csv.DictReader(file,delimiter='\t'):
            name=record['Halt']
            target=folder/record['Datei']
            if target.parent!=folder or target.suffix!='.wav':raise ValueError(target)
            if target.exists():
                print('Vorhanden',name)
                continue
            candidates=match[key(name)]
            if len(candidates)!=1:
                print('Mehrdeutig' if candidates else 'Fehlt',name)
                continue
            src=candidates[0]
            try:
                with wave.open(str(src),'rb') as wav:
                    if not wav.getnframes():raise wave.Error()
                with src.open('rb') as original,target.open('xb') as dest:copyfileobj(original,dest)
                print('Kopiert',name)
            except (wave.Error,EOFError):
                print('WAV prüfen',name)
if __name__=='__main__':
    folder=Path(__file__).resolve().parent/'Vehicles/Announcements/Wien_Sued'
    if len(sys.argv)!=2 or not Path(sys.argv[1]).is_dir():raise SystemExit('Aufruf: python Ansagen.py QUELLORDNER')
    prepare(folder,Path(sys.argv[1]))
