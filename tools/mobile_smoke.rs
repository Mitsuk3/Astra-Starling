//! Isolated tests for actual generated menu code. No Android, world or network.
extern crate self as mod_api;
#[path="mobile/astra_touch.rs"] pub mod astra_touch;
#[path="../staged/src/gameplay.rs"] mod gameplay;
pub struct Text {content:text::TextContent,children:Vec<Text>}
pub mod text {pub enum TextContent{Literal(String),Translatable{key:String,arguments:Vec<super::Text>},Other}}
#[derive(PartialEq)]pub enum HudMode{AllVisible}
pub enum KeyConflictContext{InGame}
pub trait Registrar {fn register_key_mapping(&mut self,_:KeyRegistration);}
pub struct KeyRegistration(String,String);
impl KeyRegistration{
    fn new(id: &str,key:&str)->Self{Self(id.into(),key.into())}
    fn label(self,_:&str)->Self{self}
    fn category(self,_:&str)->Self{self}
    fn context(self,_:KeyConflictContext)->Self{self}
    fn is_down(&self,h:&dyn ClientHost)->Result<bool,()>{Ok(h.held(&self.0))}
    fn consume_click(&self,h:&mut dyn ClientHost)->Result<bool,()>{Ok(h.take_click(&self.0))}
}
pub trait ClientHost {
    fn hud_mode(&self)->HudMode{HudMode::AllVisible}
    fn local_player(&self)->Option<()>{Some(())}
    fn mod_key_mapping(&self,owner:&str,id:&str)->Result<KeyRegistration,()>{
        assert_eq!(owner,"jojomod");
        Ok(KeyRegistration::new(id,""))
    }
    fn held(&self,_:&str)->bool{false}
    fn take_click(&mut self,_:&str)->bool{false}
    fn is_input_captured(&self)->bool{false}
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
    assert!(gameplay::receive(&ui,&report(0,0)));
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
    assert!(gameplay::receive(&ui,&report(1,9)));
    assert!(gameplay::select_key(&ui,"key.hotbar.2"));
    gameplay::tick(&ui,&mut host);
    assert!(host.commands.iter().any(|s|s=="/trigger jselect set 2"));
    assert!(gameplay::receive(&ui,&report(1,2)));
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

#[derive(Default)]
struct Keyboard {
    bindings: Vec<KeyRegistration>, held: String, click: String,
    typing: bool, sent: Vec<String>,
}
impl Registrar for Keyboard {
    fn register_key_mapping(&mut self,key:KeyRegistration){self.bindings.push(key);}
}
impl ClientHost for Keyboard {
    fn held(&self,id:&str)->bool{self.held==id}
    fn take_click(&mut self,id:&str)->bool{
        if self.click!=id{return false}
        self.click.clear();true
    }
    fn is_input_captured(&self)->bool{self.typing}
    fn send_chat(&mut self,s:&str)->Result<(),()>{self.sent.push(s.into());Ok(())}
}
impl Keyboard {
    fn press(&mut self,key:&str,ui:&std::sync::Mutex<gameplay::Ui>){
        let id=self.bindings.iter().find(|b|b.1==key).unwrap().0.clone();
        self.held=id.clone();self.click=id;gameplay::tick(ui,self);
    }
    fn release(&mut self,ui:&std::sync::Mutex<gameplay::Ui>){
        self.held.clear();gameplay::tick(ui,self);
    }
}
#[test]
fn r_toggles_menu_left_alt_toggles_bar_once_and_typing_is_ignored(){
    let ui=std::sync::Mutex::new(gameplay::Ui::default());
    let mut k=Keyboard::default();
    gameplay::register(&mut k);
    let r="key.keyboard.r";
    let alt="key.keyboard.left.alt";
    assert!(!k.bindings.iter().any(|b|b.1=="key.keyboard.right.alt"));
    k.typing=true;
    for key in [r,alt]{k.press(key,&ui);k.release(&ui);}
    assert!(k.sent.is_empty());
    k.typing=false;
    k.press(r,&ui); k.press(r,&ui); k.release(&ui);
    assert_eq!(k.sent,["/trigger jstatus set 1"]);
    assert!(gameplay::receive(&ui,&report(0,1)));
    let mut d=Screen{size:[400.,240.],..Default::default()};
    gameplay::draw(&ui,&k,&mut d);
    assert!(d.text.iter().any(|v|v=="9 Heavy Weather"));
    k.press(r,&ui);k.release(&ui);
    assert!(gameplay::receive(&ui,&report(0,1)));
    d.text.clear();gameplay::draw(&ui,&k,&mut d);
    assert!(!d.text.iter().any(|v|v=="9 Heavy Weather"));
    for bar in [1,0]{
        k.sent.clear();
        for _ in 0..3{k.press(alt,&ui);}
        k.release(&ui);
        assert_eq!(k.sent,["/trigger jhotbar set 1","/trigger jstatus set 1"]);
        assert!(gameplay::receive(&ui,&report(bar,1)));
        d.text.clear();gameplay::draw(&ui,&k,&mut d);
        assert_eq!(d.text.iter().any(|v|v=="Usar"),bar==1);
        assert_eq!(gameplay::select_key(&ui,"key.hotbar.1"),bar==1);
    }
}
