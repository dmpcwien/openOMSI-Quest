#[allow(dead_code)]
#[path = "../crates/omsi-sim/src/traffic/lights.rs"]
mod lights;
use lights::TrafficLightController as Signal;
use omsi_map::{AiLists, GlobalCfg, Tile};
use omsi_scenery::SceneryObject;
use std::{
    collections::{HashMap, HashSet},
    path::Path,
};
fn main() {
    let arg = std::env::args().nth(1).unwrap();
    let root = Path::new(&arg);
    let maps = root.join("maps/Wien_Sued");
    let g = GlobalCfg::load(&maps.join("global.cfg")).unwrap();
    let ai = AiLists::load(&maps.join("ailists.cfg")).unwrap();
    assert_eq!(ai.groups.len(), 2);
    assert_eq!(ai.groups[0].vehicles.len(), 3);
    let hof = omsi_vehicle::Hof::load(&root.join("HOFs/Wien_Sued.hof")).unwrap();
    let tt = omsi_timetable::TimetableData::load(&maps);
    println!(
        "{:?} {:?} {} {} {} {}",
        tt.errors,
        g.friendly_name,
        tt.lines.len(),
        tt.trips.len(),
        tt.bus_stops.len(),
        tt.stn_links.len()
    );
    assert!(tt.errors.is_empty());
    assert_eq!(tt.lines.len(), 3);
    assert_eq!(tt.trips.len(), hof.info_trips.len());
    assert_eq!(hof.bus_stops.len(), 38);
    let mut runs = 0;
    for line in &tt.lines {
        assert!(line.user_allowed && hof.has_line(&line.name));
        for tour in &line.tours {
            for tr in &tour.trips {
                let trip = tt.trip(&tr.trip).unwrap();
                assert_eq!(trip.line, line.name);
                assert!(trip.profiles.get(tr.profile as usize).is_some());
                for pair in trip.stations.windows(2) {
                    assert!(
                        tt.stn_links
                            .iter()
                            .any(|l| l.from_id == pair[0] && l.to_id == pair[1])
                    );
                }
                runs += 1;
            }
        }
    }
    let mut paths = HashMap::new();
    let mut signals = HashSet::new();
    let mut heads = Vec::new();
    let mut stops = HashSet::new();
    let mut files = HashMap::new();
    for tile in &g.tiles {
        let terrain =
            omsi_map::Terrain::load(&maps.join(format!("{}.terrain", tile.file))).unwrap();
        assert_eq!(terrain.samples(), 61);
        let t = Tile::load(&maps.join(&tile.file)).unwrap();
        for obj in &t.objects {
            let path = root.join(obj.file.replace('\\', "/"));
            assert!(path.exists(), "{path:?}");
            let def = files
                .entry(path.clone())
                .or_insert_with(|| SceneryObject::load(&path).unwrap());
            if def.is_bus_stop {
                assert_eq!(def.scripts.scripts.len(),1);
                assert!(def.scripts.scripts[0].is_file());
                assert_eq!(def.scripts.stringvarlists.len(),1);
                assert!(def.scripts.stringvarlists[0].is_file());
                assert_eq!(def.model.text_textures.len(),6);
                let slots: Vec<_>=def.model.meshes.iter().flat_map(|m| &m.materials).filter_map(|m|m.use_text_texture).collect();
                assert_eq!(slots,vec![0,1,2,3,4,5]);
                let cabin = omsi_vehicle::PassengerCabin::load(
                    &path
                        .parent()
                        .unwrap()
                        .join(def.passenger_cabin.as_ref().unwrap()),
                )
                .unwrap();
                assert_eq!(cabin.pass_positions.len(), 16);
                assert!(
                    obj.extra[1].parse::<usize>().unwrap()
                        >= obj.extra[2].parse::<usize>().unwrap()
                );
                stops.insert(obj.id);
            }
            if !def.traffic_lights.is_empty() {
                signals.insert(obj.id);
                let mut ctrl = Signal::from_program(
                    def.traffic_lights
                        .iter()
                        .map(|l| {
                            (
                                l.phases.iter().map(|p| (p.state, p.duration)).collect(),
                                l.approach_dist,
                            )
                        })
                        .collect(),
                    def.traffic_lights_group,
                    &def.traffic_light_stop,
                    &def.traffic_light_jump,
                );
                ctrl.start(0.);
                let mut seen = [false; 2];
                for _ in 0..1440 {
                    let a = Signal::allows_go(ctrl.state(0));
                    let b = Signal::allows_go(ctrl.state(1));
                    assert!(!(a && b));
                    seen[0] |= a;
                    seen[1] |= b;
                    ctrl.advance(0.1);
                }
                assert_eq!(seen, [true, true]);
                assert_eq!(def.traffic_lights.len(), 2);
                for light in &def.traffic_lights {
                    assert_eq!(light.phases.iter().map(|p| p.duration).sum::<f32>(), 72.);
                }
                assert!(def.path_traffic_light.iter().any(|n| *n >= 0));
            }
            if def.is_traffic_light {
                heads.push(obj.var_parent.unwrap());
            }
            assert!(
                paths
                    .insert((obj.id, tile.index), def.paths.len())
                    .is_none()
            );
        }
    }
    for id in &heads {
        assert!(signals.contains(id));
    }
    for s in &tt.bus_stops {
        assert!(stops.contains(&s.object_id));
    }
    for link in &tt.stn_links {
        assert!(!link.entries.is_empty());
        for e in &link.entries {
            let v = e.values;
            assert!(paths[&(v[0] as i64, v[2] as usize)] > v[1] as usize);
        }
    }
    let mut meshes = 0;
    for f in root
        .join("Sceneryobjects/Wien_Sued/model")
        .read_dir()
        .unwrap()
    {
        let path = f.unwrap().path();
        let mesh = omsi_o3d::load_mesh(&path).unwrap_or_else(|e| panic!("{path:?}: {e:?}"));
        assert!(!mesh.vertices.is_empty());
        meshes += 1;
    }
    println!(
        "{} tiles, {} runs, {} stops, {} controllers, {} lights, {} models",
        g.tiles.len(),
        runs,
        stops.len(),
        signals.len(),
        heads.len(),
        meshes
    );
}
