
#[cfg(test)]
mod stand_pose_audit {
    use super::*;
    #[derive(Default)]
    struct Bounds { left:bool, right:bool, stray:bool, front:f32, rear:f32 }
    impl QuadSink for Bounds {
        fn quad(&mut self,q:Quad)->Result<(),String> {
            for v in q.vertices {
                let [x,y,z]=v.position;
                if y>1.7 && x.abs()>0.54 { self.stray=true; }
                if (0.65..1.2).contains(&y) {
                    self.left |= x < -0.36;
                    self.right |= x > 0.36;
                }
                if (1.0..1.85).contains(&y) {
                    self.front=self.front.max(z);
                    self.rear=self.rear.max(-z);
                }
            }
            Ok(())
        }
    }
    #[test]
    fn check_arms_in_renderer_output() {
        let mut tested=0;
        registry::register_all(|entry,model| {
            match entry.model {
                "ger"|"gold_experience" => {
                    tested+=1;
                    for clip in ["","idle_preview","move_preview"] {
                        for frame in 0..=40 {
                            let mut b=Bounds::default();
                            model.quads(&model.pose(clip,frame as f32/20.)?,&mut b)?;
                            assert!(b.left && b.right && !b.stray,"{} {} {}",entry.id,clip,frame);
                        }
                    }
                }
                "star_platinum"|"the_world" => {
                    tested+=1;
                    let mut b=Bounds::default();
                    model.quads(&model.pose("barrage",0.06)?,&mut b)?;
                    assert!(b.front>b.rear,"{} {} {}",entry.id,b.front,b.rear);
                }
                _ => {}
            }
            Ok(())
        }).unwrap();
        assert_eq!(tested,4);
    }
}
