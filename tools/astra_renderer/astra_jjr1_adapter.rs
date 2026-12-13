//! Runtime JJR1 archive renderer, using the original ported mesh and animation tracks.
use super::astra_jjr1::{self as core, Model, Quad, QuadSink};
use core::action_sync::{ActionBus, ActionEvent, Animator};
use mod_api::{BlockEntityDrawContext, EntityRenderState, EntityRenderer};
use serde::Deserialize;
use std::{collections::{BTreeMap,HashMap},io::{Cursor,Read},path::Path,sync::{Arc,Mutex,OnceLock}};
static ACTIONS:OnceLock<Mutex<ActionBus>>=OnceLock::new();
fn actions()->&'static Mutex<ActionBus>{ACTIONS.get_or_init(||Mutex::new(ActionBus::default()))}
// This bridge is for the authoritative server-synchronized action producer, not input guesses.
pub(super) fn accept_action(event:ActionEvent)->bool{actions().lock().map(|mut x|x.accept(event)).unwrap_or(false)}
pub(super) fn remove_action(id:u32){if let Ok(mut x)=actions().lock(){x.remove(id);}}
pub(super) fn clear_actions(){if let Ok(mut x)=actions().lock(){x.clear();}}
#[derive(Deserialize)]
struct Index{schema:u32,entities:Vec<Entry>}
#[derive(Deserialize)]
struct Entry{entity:String,file:String,sprite:String,kind:String}
struct Sink<'a>{draw:&'a mut dyn BlockEntityDrawContext,sprite:&'a str}
impl QuadSink for Sink<'_>{
    fn quad(&mut self,q:Quad)->Result<(),String>{
        let (corners,uv)=core::sdk_face(q)?;
        // A scale-to-zero visibility track collapses all four corners. Do not submit it.
        if corners.iter().all(|point| *point == corners[0]) { return Ok(()); }
        if self.draw.quad(self.sprite,corners,uv,0xFFFFFF){Ok(())}else{Err("Astra JJR1 draw failed".into())}
    }
}
// A marker carries only the name of an already loaded local clip, its duration and a restart bit.
fn clip_marker(raw:&str)->Option<(&str,u32,u8)>{
    if raw.len()>128{return None}
    let mut fields=raw.split('|');
    if fields.next()? != "AstraClip" {return None}
    let clip=fields.next()?;
    if clip.is_empty() || clip.len()>96 || !clip.bytes().all(|c|c.is_ascii_alphanumeric() || b"_.- ".contains(&c)){return None}
    let ticks=fields.next()?.parse::<u32>().ok()?;
    let restart=fields.next()?.parse::<u8>().ok()?;
    if !(1..=1200).contains(&ticks)||restart>1||fields.next().is_some(){return None}
    Some((clip,ticks,restart))
}
struct Renderer{model:Model,sprite:String,animators:Mutex<HashMap<u32,(i64,Animator,Option<f32>,Option<(String,f32)>)>>}
impl EntityRenderer for Renderer{
    fn submit(&self,entity:&EntityRenderState,draw:&mut dyn BlockEntityDrawContext)->Result<(),String>{
        let seconds=entity.age/20.0;
        if !seconds.is_finite()||seconds<0.0{return Err("invalid age".into())}
        let event=actions().lock().map_err(|_|"action lock")?.event(entity.id,seconds).cloned();
        let speed=entity.living.as_ref().map(|l|l.walk_animation_speed).unwrap_or(0.0);
        let pose={
            let now=draw.game_time();
            let mut states=self.animators.lock().map_err(|_|"animation lock")?;
            states.retain(|_,(last,_,_,_)|now>=*last && now.saturating_sub(*last)<=1200);
            if states.len()>=512&&!states.contains_key(&entity.id){
                if let Some(old)=states.iter().min_by_key(|(_, (last,_,_,_))|*last).map(|(id,_)|*id){states.remove(&old);}
            }
            let (last,animator,strike,marker)=states.entry(entity.id).or_default();
            *last=now;
            let attack=entity.render_data(super::astra_strike_key()).copied();
            if attack.is_some() {
                if strike.is_none_or(|t|t>seconds){*strike=Some(seconds);}
            } else {*strike=None;}
            let raw=entity.render_data(super::astra_clip_key());
            let named=raw.and_then(|s|clip_marker(s)).filter(|(clip,_,_)|self.model.has_clip(clip));
            let named_event=if let (Some(raw),Some((clip,ticks,restart)))=(raw,named){
                if marker.as_ref().is_none_or(|(old,start)|old!=raw || *start>seconds){
                    *marker=Some((raw.clone(),seconds));
                }
                let start=marker.as_ref().map(|(_,t)|*t).unwrap_or(seconds);
                let duration=ticks as f32/20.0;
                (seconds<start+duration).then(||ActionEvent{
                    entity:entity.id,sequence:(u64::from(start.to_bits())<<1)|u64::from(restart),
                    start_age:start,duration,clip:clip.into()
                })
            }else{*marker=None;None};
            let visual=event.or(named_event).or_else(||{
                if named.is_some(){return None}
                let (clip,start,duration)=if let Some(t)=*strike {
                    if attack==Some(true) {
                        (self.model.first_clip(&["barrage","poison_barrage"]),t,1.2)
                    } else {
                        (self.model.first_clip(&["light","combo_punch","rekka1","heavy"]),t,0.6)
                    }
                } else if seconds<0.65 && self.model.has_clip("summon") {
                    ("summon",0.0,0.65)
                } else {return None};
                if clip.is_empty() || seconds>=start+duration{return None}
                Some(ActionEvent{entity:entity.id,sequence:u64::from(start.to_bits()),start_age:start,duration,clip:clip.into()})
            });
            animator.update(&self.model,seconds,speed,visual.as_ref())?
        };
        draw.push();
        if let Some(l)=&entity.living{draw.rotate_about([0.,1.,0.],-l.body_rot,[0.;3]);draw.scale([l.scale*l.age_scale;3]);}
        else{draw.rotate_about([0.,1.,0.],-entity.yaw,[0.;3]);draw.rotate_about([1.,0.,0.],entity.pitch,[0.;3]);}
        let result=self.model.quads(&pose,&mut Sink{draw,sprite:&self.sprite});
        draw.pop();result
    }
}
fn valid(s:&str)->bool{!s.is_empty()&&s.len()<128&&s.bytes().all(|b|b.is_ascii_lowercase()||b.is_ascii_digit()||b"_-".contains(&b))}
fn entry_bytes<R:Read+std::io::Seek>(z:&mut zip::ZipArchive<R>,name:&str,limit:u64)->Result<Vec<u8>,String>{
    let f=z.by_name(name).map_err(|e|e.to_string())?;
    if f.size()>limit{return Err("JJR1 entry too large".into())}
    let mut data=Vec::new();f.take(limit+1).read_to_end(&mut data).map_err(|e|e.to_string())?;
    if data.len() as u64>limit{return Err("JJR1 entry too large".into())}Ok(data)
}
fn load(data:&[u8])->Result<BTreeMap<String,Arc<dyn EntityRenderer>>,String>{
    let mut z=zip::ZipArchive::new(Cursor::new(data)).map_err(|e|e.to_string())?;
    let idx:Index=serde_json::from_slice(&entry_bytes(&mut z,"astra-jjr1.json",256*1024)?).map_err(|e|e.to_string())?;
    if idx.schema!=1||idx.entities.len()>128{return Err("bad JJR1 index".into())}
    let mut out=BTreeMap::new();
    for e in idx.entities{
        let Some(id)=e.entity.strip_prefix("jojo_starling:") else{continue};
        if !valid(id)||id=="anubis"||id=="mr_president"||!matches!(e.kind.as_str(),"stand"|"npc"|"effect"){continue}
        let Some(model)=e.file.strip_prefix("astra_jjr1/").and_then(|p|p.strip_suffix(".bin")) else{continue};
        if !valid(model)||e.sprite!=format!("jojo_starling:entity/ported/{model}")||out.contains_key(&e.entity){continue}
        let parsed=(||->Result<Model,String>{
            let model=Model::load(&entry_bytes(&mut z,&e.file,4*1024*1024)?)?;
            core::validate_limits(&model)?;
            core::preflight_model(&model)?;
            Ok(model)
        })();
        match parsed {
            Ok(model)=>{out.insert(e.entity,Arc::new(Renderer{model,sprite:e.sprite,animators:Mutex::new(HashMap::new())}) as Arc<dyn EntityRenderer>);}
            Err(err)=>log::warn!("Astra JJR1 {}: {err}",e.entity),
        }
    }
    Ok(out)
}
pub(super) fn renderers()->BTreeMap<String,Arc<dyn EntityRenderer>>{
    let mut base=load(include_bytes!("astra_jjr1_default.zip")).unwrap_or_else(|e|{log::warn!("Astra JJR1 base: {e}");BTreeMap::new()});
    if let Some(dir)=std::env::var_os("ASTRA_UNIVERSAL_MODELS"){
        for name in ["universal-models.smod","universal-models.hmod","universal-models.zip"]{
            let path=Path::new(&dir).join(name);
            if !path.is_file(){continue}
            let external=(||->Result<_,String>{
                let f=std::fs::File::open(path).map_err(|e|e.to_string())?;
                let mut bytes=Vec::new();f.take(32*1024*1024+1).read_to_end(&mut bytes).map_err(|e|e.to_string())?;
                if bytes.len()>32*1024*1024{return Err("JJR1 pack too large".into())}
                load(&bytes)
            })();
            match external {
                Ok(entries) if !entries.is_empty()=>{base.extend(entries);break},
                Ok(_)=>continue,
                Err(e)=>log::warn!("Astra JJR1 external: {e}; trying next archive")
            }
        }
    }
    base
}

#[cfg(test)]
mod marker_tests{
    use super::clip_marker;
    #[test] fn accepts_named_clip_and_restart(){
        assert_eq!(clip_marker("AstraClip|wormhole_teleport|24|1"),Some(("wormhole_teleport",24,1)));
        assert_eq!(clip_marker("AstraClip|summon|20|0"),Some(("summon",20,0)));
    }
    #[test] fn rejects_invalid_markers(){
        for s in ["AstraClip|../foo|20|0","AstraClip|idle|0|1","AstraClip|idle|1201|1","AstraClip|idle|20|2","AstraClip|idle|20|0|extra","Astra · Ataque"]{
            assert!(clip_marker(s).is_none(),"{s}");
        }
    }
}
