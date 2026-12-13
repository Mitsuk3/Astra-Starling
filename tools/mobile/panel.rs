#[path="ready.rs"] mod ready;
use mod_api::astra_touch;
fn panel_command(u:&mut Ui, key:u8, cmds:&mut Vec<String>) {
    u.waiting=true;u.age=0;if !u.request {u.poll=20;}
    match key {
        1=>{u.menu=!u.menu;u.tree=false;}
        2=>{u.menu=false;cmds.push("/trigger jhotbar set 1".into());}
        3=>cmds.push("/trigger jsummon set 1".into()),
        4=>cmds.push("/trigger jability set 1".into()),
        5=>cmds.push("/trigger jactreq set 1".into()),
        6=>{u.tree=!u.tree || !u.menu;u.menu=true;}
        7=>cmds.push("/trigger juse set 1".into()),
        11..=19=>{
            let n=i32::from(key)-10;
            if let Some(s)=u.snapshot {
                if !ready::slots(s.stand).contains(&n){return}
                if s.bar!=1 {cmds.push("/trigger jhotbar set 1".into());}
                u.pending=Some(n);u.menu=false;
            }
        }
        21..=26=>cmds.push(format!("/trigger jbuy set {}",key-20)),
        _=>{}
    }
}
type Targets=Vec<([f32;4],u8)>;
fn button(d:&mut dyn DrawContext,buttons:&mut Targets,r:[f32;4],id:u8,text:&str,on:bool) {
    if id!=0 { buttons.push((r,id)); }
    let [x,y,w,h]=r;
    d.fill(r,if on {0xFF7648AD} else if id==0 {0xDA231E32} else {0xEE392D50});
    d.fill([x,y+h-1.5,w,1.5],if on {0xFFFFD665} else {0xFF705092});
    let k=0.8_f32.min((w-4.)/(text.chars().count().max(1) as f32*6.));
    d.text_scaled(text,[x+3.,y+(h-8.*k)/2.],k,if id==0 {0xFFACA0B9}else{0xFFFFFFFF},true);
}
pub fn draw(ui:&Mutex<Ui>,host:&dyn ClientHost,d:&mut dyn DrawContext) {
    let [w,h]=d.size();
    if !host.playing() || host.hud_mode()!=HudMode::AllVisible || host.local_player().is_none() || w<190. || h<130. {
        astra_touch::show([w,h],vec![]);return
    }
    let u=ui.lock().unwrap_or_else(|e|e.into_inner());
    let mut hits=vec![];
    let s=u.snapshot.unwrap_or_default();
    let entry=catalog::STANDS.iter().find(|v|v.0==s.stand);
    let name=entry.map_or("Sem Stand",|v|v.1);
    let list=entry.map_or(&[][..],|v|v.2);
    let live=ready::slots(s.stand);
    if !u.menu {
        let columns=if w>=380. {4}else{2};
        for (i,(id,txt)) in [(1,"JoJo"),(2,"Barra"),(3,if s.active==1 {"Voltar"}else{"Invocar"}),(7,"Item")].iter().enumerate(){
            button(d,&mut hits,[4.+(i%columns) as f32*39.,24.+(i/columns) as f32*19.,37.,17.],*id,txt,(*id==2&&s.bar==1)||(*id==3&&s.active==1));
        }
        if s.bar==1 && s.stand>0 && w>=300. {
            let width=(w*0.44).min(182.);
            let x=(w-width)*0.5;let y=h-54.;
            let step=width/9.;
            d.fill([x,y-15.,width,37.],0xEC140F24);
            let selected=list.get(s.slot.wrapping_sub(1) as usize).copied().unwrap_or("Escolha um poder");
            let title=if live.contains(&s.slot){selected}else{"Escolha um poder"};
            let label=format!("{}   •   E {}   •   {:.1}s",title,s.energy,s.cooldown as f32/20.);
            d.text_scaled(&label,[x+3.,y-13.],0.72,0xFFF9F0FF,true);
            d.fill([x,y-4.,width*s.energy as f32/100.,2.5],0xFF52E9CC);
            for i in 1..=9 {
                let ok=live.contains(&i);
                let txt=if ok{i.to_string()}else{"-".into()};
                button(d,&mut hits,[x+(i-1) as f32*step,y,step-1.,21.],if ok {10+i as u8}else{0},&txt,ok&&s.slot==i);
            }
            button(d,&mut hits,[x+(width-62.)/2.,y-36.,62.,18.],if live.contains(&s.slot)&&s.cooldown==0{4}else{0},"Usar poder",s.cooldown==0);
        }
    }else{
        let width=(w-10.).min(270.);let height=(h-8.).min(185.);
        let x=(w-width)/2.;let y=(h-height)/2.;
        let rect=[x,y,width,height];
        hits.push((rect,0));
        d.fill(rect,0xF919132A);d.fill([x,y,width,2.],0xFFBE8BFF);
        d.text_scaled(if u.snapshot.is_none() {"Sincronizando..."}else{name},[x+6.,y+7.],0.86,0xFFFDEFFF,true);
        button(d,&mut hits,[x+width-22.,y+3.,19.,16.],1," X",false);
        let info=format!("Energia {}   •   Pontos {}   •   Recarga {:.1}s",s.energy,s.points,s.cooldown as f32/20.);
        d.text_scaled(&info,[x+6.,y+20.],0.72,0xFF80E8DE,true);
        let labels=["Força","Velocidade","Defesa","Potência","Recarga","Duração"];
        let n=if u.tree{6}else{list.len().min(9)};
        let row=(height-56.)/((n+1)/2).max(1) as f32;
        let col=(width-10.)/2.;
        for i in 0..n {
            let slot=i as i32+1;
            let ok=live.contains(&slot);
            let (id,txt)=if u.tree {
                let level=s.levels[i];
                let cost=(if i<3 {2}else{4})*(level+1);
                let unlocked=i<3 || s.levels[i-3]>=3;
                (if s.stand>0 && unlocked && level<10 && s.points>=cost {21+i as u8}else{0},
                 format!("{} {}  {}",labels[i],level,if !unlocked{format!("{} 3",labels[i-3])}else if level<10{format!("{} pts",cost)}else{"MAX".into()}))
            }else{
                (if ok{11+i as u8}else{0},format!("{} {}",if ok{slot.to_string()}else{"-".into()},list[i]))
            };
            button(d,&mut hits,[x+5.+(i%2) as f32*col,y+31.+(i/2) as f32*row,col-2.,row-2.],id,&txt,!u.tree&&ok&&slot==s.slot);
        }
        if n==0 {d.text_scaled("Segure uma flecha ou relíquia",[x+6.,y+43.],0.8,0xFFFFD665,true); button(d,&mut hits,[x+6.,y+56.,width-12.,20.],7,"Usar item na mão",false);}
        for (i,(key,txt)) in [(6,if u.tree{"Poderes"}else{"Árvore"}),(2,"Barra"),(3,if s.active==1{"Recolher"}else{"Invocar"}),(5,"ACT")].iter().enumerate(){
            button(d,&mut hits,[x+4.+i as f32*(width-8.)/4.,y+height-21.,(width-8.)/4.-2.,18.],if *key==5&&s.max_act==0{0}else{*key},txt,*key==2&&s.bar==1);
        }
    }
    astra_touch::show([w,h],hits);
}
