
#[cfg(test)]
mod astra_v12_clip_audit {
    use super::*;
    use super::action_sync::{ActionBus, ActionEvent, Animator};
    struct AuditSink(usize);
    impl QuadSink for AuditSink {
        fn quad(&mut self, q: Quad) -> Result<(),String> {
            sdk_face(q)?;
            self.0 += 1;
            Ok(())
        }
    }
    #[test]
    fn every_original_clip_and_action_transition() {
        let mut models=0;
        let mut clips=0;
        registry::register_all(|entry, model| {
            models += 1;
            validate_limits(&model)?;
            let mut names=std::collections::HashSet::new();
            let mut inventory=Vec::new();
            for (i,clip) in model.animations.iter().enumerate() {
                if !names.insert(clip.name.as_str()) {return Err(format!("duplicate clip {}",clip.name));}
                let duration=clip.channels.iter().filter_map(|ch|ch.time.last().copied()).fold(0.0_f32,f32::max);
                if !duration.is_finite() || duration<0.0 {return Err("invalid duration".into());}
                for t in [0.0,duration*0.25,duration*0.5,duration*0.75,duration] {
                    let mut sink=AuditSink(0);
                    model.quads(&model.pose(&clip.name,t)?,&mut sink)?;
                }
                // Exercise the exact original action name rather than fabricating missing clips.
                let mut bus=ActionBus::default();
                let event=ActionEvent{entity:1,sequence:i as u64+1,start_age:1.0,duration:duration.clamp(0.25,120.0),clip:clip.name.clone()};
                assert!(bus.accept(event.clone()));
                assert!(!bus.accept(event.clone()));
                let mut animator=Animator::default();
                for age in [0.0,1.0,1.05,1.0+event.duration*0.5,1.0+event.duration+0.2] {
                    let pose=animator.update(&model,age,0.0,bus.event(1,age))?;
                    model.quads(&pose,&mut AuditSink(0))?;
                }
                bus.remove(1);
                assert!(bus.event(1,1.0).is_none());
                inventory.push(clip.name.clone());
                clips += 1;
            }
            inventory.sort();
            println!("ASTRA_CLIPS\t{}\t{}",entry.id,inventory.join(","));
            Ok(())
        }).unwrap();
        assert_eq!(models,88);
        assert!(clips>0);
        println!("ASTRA_TOTAL\t{}\t{}",models,clips);
    }
}
