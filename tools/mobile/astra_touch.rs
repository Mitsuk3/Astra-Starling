//! Touch targets of the last drawn JoJo HUD, shared with the Android input loop.
use std::sync::Mutex;
use std::time::Instant;
type Rect = ([f32;4],u8);
#[derive(Default)]
struct Layout {
    hits: Vec<Rect>,
    held: Vec<u64>,
    queue: Vec<u8>,
    rendered: Option<Instant>,
}
static STATE: Mutex<Option<Layout>> = Mutex::new(None);

/// Publish the currently visible controls in logical HUD units.
pub fn show(size:[f32;2], mut hits:Vec<Rect>) {
    for (r,_) in &mut hits {
        for i in 0..4 {r[i]/=size[i%2].max(1.0);}
    }
    let mut lock=STATE.lock().unwrap_or_else(|e|e.into_inner());
    let s=lock.get_or_insert_with(Layout::default);
    if hits.is_empty(){s.queue.clear();}
    s.hits=hits;
    s.rendered=Some(Instant::now());
}
/// Return whether the HUD owns this finger and enqueue a tap on initial contact.
pub fn input(id:u64, start:bool, end:bool, p:[f32;2], playing:bool)->bool {
    let mut lock=STATE.lock().unwrap_or_else(|e|e.into_inner());
    let Some(s)=lock.as_mut() else {return false};
    if let Some(i)=s.held.iter().position(|v|*v==id) {
        if end || start {s.held.swap_remove(i);}
        if !start {return true}
    }
    if !playing || !start || s.held.len()>=16 ||
       !s.rendered.is_some_and(|t|t.elapsed().as_millis()<350) {return false}
    for &([x,y,w,h],action) in s.hits.iter().rev() {
        if p[0]>=x && p[1]>=y && p[0]<x+w && p[1]<y+h {
            s.held.push(id);
            if action!=0 && s.queue.len()<8 {s.queue.push(action)}
            return true
        }
    }
    false
}
/// Drain pending taps on the client tick thread.
pub fn take()->Vec<u8>{
    let mut lock=STATE.lock().unwrap_or_else(|e|e.into_inner());
    lock.as_mut().map(|s|std::mem::take(&mut s.queue)).unwrap_or_default()
}
/// Release stale targets and input when the world closes.
pub fn reset(){*STATE.lock().unwrap_or_else(|e|e.into_inner())=None;}
#[test]
fn mobile_tap_once(){
    show([400.,200.],vec![([0.,0.,400.,200.],0),([110.,40.,50.,20.],7)]);
    assert!(!input(1,true,false,[0.3,0.25],false));
    assert!(input(1,true,false,[0.3,0.25],true));
    assert!(input(1,false,false,[0.9,0.8],true));
    assert!(input(1,false,true,[0.9,0.8],false));
    assert_eq!(take(),[7]);
    assert!(input(3,true,false,[0.1,0.7],true));
    assert!(take().is_empty());
    reset();
}
