//! Isolated tests for actual generated menu code. No Android, world or network.
extern crate self as mod_api;
#[path="mobile/astra_touch.rs"] pub mod astra_touch;
#[path="../staged/src/gameplay.rs"] mod gameplay;
pub struct Text {content:text::TextContent,children:Vec<Text>}
pub mod text {pub enum TextContent{Literal(String),Other}}
#[derive(PartialEq)]pub enum HudMode{AllVisible}
pub enum KeyConflictContext{InGame}
pub trait Registrar {fn register_key_mapping(&mut self,_:KeyRegistration);}
pub struct KeyRegistration;
impl KeyRegistration{
    fn new(_: &str,_:&str)->Self{Self}
    fn label(self,_:&str)->Self{self}
    fn category(self,_:&str)->Self{self}
    fn context(self,_:KeyConflictContext)->Self{self}
    fn is_down(&self,_:&dyn ClientHost)->Result<bool,()>{Ok(false)}
    fn consume_click(&self,_:&mut dyn ClientHost)->Result<bool,()>{Ok(false)}
}
pub trait ClientHost {
    fn hud_mode(&self)->HudMode{HudMode::AllVisible}
    fn local_player(&self)->Option<()>{Some(())}
    fn mod_key_mapping(&self,_:&str,_:&str)->Result<KeyRegistration,()>{Ok(KeyRegistration)}
    fn is_input_captured(&self)->bool{true}
    fn send_chat(&mut self,s:&str)->Result<(),()>;
}
pub trait DrawContext {
    fn size(&self)->[f32;2];
    fn fill(&mut self,r:[f32;4],color:u32);
    fn text_scaled(&mut self,t:&str,at:[f32;2],s:f32,c:u32,shadow:bool);
}
#[derive(Default)] struct Screen{commands:Vec<String>,text:Vec<String>,size:[f32;2]}
impl ClientHost for Screen{
    fn send_chat(&mut self,s:&str)->Result<(),()>{self.commands.push(s.into());Ok(())}
}
impl DrawContext for Screen{
    fn size(&self)->[f32;2]{self.size}
    fn fill(&mut self,[x,y,w,h]:[f32;4],col:u32){
        println!("RECT {x} {y} {w} {h} {col:08X}");
        assert!(x>=0.&&y>=0.&&w>=0.&&h>=0.&&x+w<=self.size[0]+0.01&&y+h<=self.size[1]+0.01);
    }
    fn text_scaled(&mut self,t:&str,[x,y]:[f32;2],s:f32,c:u32,_:bool){
        println!("TEXT {x} {y} {s} {c:08X} {t}");
        self.text.push(t.to_owned())
    }
}
fn report(bar:i32,slot:i32)->Text{
    Text{content:text::TextContent::Literal(format!("[ASTRAJOJO12]7,1,{bar},{slot},10,100,0,0,0,0,0,0,0,0")),children:vec![]}
}
fn tap(x:f32,y:f32){
    assert!(astra_touch::input(1,true,false,[x/400.,y/240.],true));
    assert!(astra_touch::input(1,false,true,[x/400.,y/240.],true));
}
#[test]
fn panel_selection_activation_and_upgrades(){
    let ui=std::sync::Mutex::new(gameplay::Ui::default());
    let mut host=Screen::default();
    let mut d=Screen{size:[400.,240.],..Default::default()};
    gameplay::draw(&ui,&host,&mut d);
    assert!(!gameplay::receive(&ui,&report(0,0)));
    tap(14.,30.);
    gameplay::tick(&ui,&mut host);
    assert_eq!(host.commands,["/trigger jstatus set 1"]);
    assert!(gameplay::receive(&ui,&report(0,0)));
    println!("PANEL menu");
    gameplay::draw(&ui,&host,&mut d);
    assert!(d.text.iter().any(|s|s=="9 Heavy Weather"));
    tap(100.,171.);
    gameplay::tick(&ui,&mut host);
    assert!(host.commands.ends_with(&["/trigger jhotbar set 1".into(),"/trigger jselect set 9".into(),"/trigger jstatus set 1".into()]));
    assert!(gameplay::receive(&ui,&report(1,9)));
    println!("PANEL bar");
    gameplay::draw(&ui,&host,&mut d);
    println!("PANEL end");
    tap(300.,186.);
    gameplay::tick(&ui,&mut host);
    assert!(host.commands.iter().any(|s|s=="/trigger jability set 1"));
    assert!(gameplay::select_key(&ui,"key.hotbar.2"));
    gameplay::tick(&ui,&mut host);
    assert!(host.commands.iter().any(|s|s=="/trigger jselect set 2"));
    tap(16.,32.);gameplay::tick(&ui,&mut host);gameplay::draw(&ui,&host,&mut d);
    println!("PANEL tree");
    tap(100.,195.);gameplay::tick(&ui,&mut host);gameplay::draw(&ui,&host,&mut d);
    assert!(d.text.iter().any(|s|s.contains("Força 0")));
    println!("PANEL end");
    tap(120.,70.);gameplay::tick(&ui,&mut host);
    assert!(host.commands.iter().any(|s|s=="/trigger jbuy set 1"));
    for size in [[190.,130.],[320.,180.],[427.,240.],[640.,360.]]{
        d.size=size;gameplay::draw(&ui,&host,&mut d);
    }
}
