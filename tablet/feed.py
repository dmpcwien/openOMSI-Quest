"""Extract a single service day from Wiener Linien GTFS, retaining variants."""
import csv, io, zipfile, datetime, collections, sys, json
from pathlib import Path
from urllib.request import urlretrieve

URL = 'https://www.wienerlinien.at/ogd_realtime/doku/ogd/gtfs/gtfs.zip'
LINES = ('68A','68B','15A')

def extract(source, date):
    weekday = datetime.datetime.strptime(date,'%Y%m%d').weekday()
    with zipfile.ZipFile(source) as z:
        def rows(table, fast=False):
            with z.open(table+'.txt') as f:
                lines = io.TextIOWrapper(f, encoding='utf-8-sig', newline='')
                reader = csv.DictReader(lines)
                if fast:
                    fields = reader.fieldnames
                    for line in lines:
                        if line.split(',',1)[0].strip('"') in trips:
                            yield dict(zip(fields,next(csv.reader([line]))))
                else:
                    yield from reader
        active = {r['service_id'] for r in rows('calendar') if r['start_date']<=date<=r['end_date'] and list(r.values())[1+weekday]=='1'}
        for r in rows('calendar_dates'):
            if r['date']==date:
                (active.add if r['exception_type']=='1' else active.discard)(r['service_id'])
        routes = {r['route_id']:r['route_short_name'] for r in rows('routes') if r['agency_id']=='04' and r['route_short_name'] in LINES}
        trips = {r['trip_id']:r for r in rows('trips') if r['route_id'] in routes and r['service_id'] in active}
        shapes = {r['shape_id']:[] for r in trips.values()}
        for r in rows('shapes'):
            if r['shape_id'] in shapes:
                shapes[r['shape_id']].append((int(r['shape_pt_sequence']),float(r['shape_pt_lon']),float(r['shape_pt_lat']),float(r['shape_dist_traveled'])))
        stops = {r['stop_id']:[r['stop_name'],float(r['stop_lon']),float(r['stop_lat'])] for r in rows('stops')}
        runs = collections.defaultdict(list)
        for r in rows('stop_times',True):
            h,m,s = map(int,r['departure_time'].split(':'))
            runs[r['trip_id']].append((int(r['stop_sequence']),r['stop_id'],h*60+m+s/60,float(r['shape_dist_traveled'])))
        assert len(runs)==len(trips) and trips, 'No complete service for this date'
        patterns = {}
        for tid,run in runs.items():
            t=trips[tid]
            run.sort()
            ids = tuple(x[1] for x in run)
            key = (routes[t['route_id']],t['direction_id'],t['shape_id'],t['trip_headsign'],ids)
            p=patterns.setdefault(key,dict(line=key[0],direction=key[1],shape=key[2],head=key[3],ids=ids,dist=[x[3] for x in run],profiles=[],runs=[]))
            start=run[0][2]
            times=[round(x[2]-start,4) for x in run]
            if times not in p['profiles']: p['profiles'].append(times)
            p['runs'].append([start,p['profiles'].index(times)])
        variants=sorted(patterns.values(),key=lambda p:(LINES.index(p['line']),p['direction'],-len(p['runs'])))
        for p in variants: p['runs'].sort()
        return dict(date=date,source=URL,patterns=variants,shapes={k:[a[1:] for a in sorted(v)] for k,v in shapes.items()},stops={i:stops[i] for i in sorted({i for p in variants for i in p['ids']})})

if __name__=='__main__':
    source = Path(sys.argv[1] if len(sys.argv)>1 else 'gtfs.zip')
    if not source.exists(): urlretrieve(URL,source)
    data=extract(source,sys.argv[2] if len(sys.argv)>2 else datetime.date.today().strftime('%Y%m%d'))
    Path('routes.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    for p in data['patterns']: print(p['line'],p['direction'],p['head'],len(p['ids']),len(p['runs']),p['dist'][-1],len(data['shapes'][p['shape']]))
