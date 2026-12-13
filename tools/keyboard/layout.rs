// A 400 x 225 logical canvas using the same proportions as the editable layout.
fn sprite(d:&mut dyn DrawContext,stand:i32,index:usize,rect:[f32;4]){
    let id=if stand==7{format!("jojomod:astra/weather_{}",index+1)}
           else{format!("jojomod:astra/{}_{}",stand,index)};
    d.sprite_whole(&id,rect,None);
}
const GOLD:u32=0xFFFFDC6B;
const WHITE:u32=0xFFFAF8FF;
const MINT:u32=0xFF55F2D3;
const MUTED:u32=0xFFBCB5D3;
const PANEL:u32=0xFF201D36;
const BASE:u32=0xFA121020;

pub fn draw(ui:&Mutex<Ui>,host:&dyn ClientHost,d:&mut dyn DrawContext){
    let [w,h]=d.size();
    if host.hud_mode()!=HudMode::AllVisible || host.local_player().is_none() || w<190. || h<130. {return}
    let (menu,tree,status)={
        let u=ui.lock().unwrap_or_else(|e|e.into_inner());
        (u.menu,u.tree,u.snapshot)
    };
    let s=status.unwrap_or_default();
    let entry=catalog::STANDS.iter().find(|v|v.0==s.stand);
    let name=entry.map_or("Sem Stand",|v|v.1);
    let list=entry.map_or(&[][..],|v|v.2);
    let live=ready::slots(s.stand);
    let current=list.get(s.slot.wrapping_sub(1) as usize).copied().unwrap_or("Escolha um poder");
    if !menu {
        if s.bar!=1 {return}
        let k=((w-8.)/320.).min(1.);
        let x=(w-320.*k)*0.5;let y=h-39.-47.*k;
        d.fill([x,y,320.*k,47.*k],BASE);
        d.fill([x,y,3.2*k*s.energy as f32,1.5*k],MINT);
        d.text_scaled("Alt esq.  Itens",[x+4.*k,y+5.*k],0.67*k,MUTED,true);
        d.text_scaled(current,[x+79.*k,y+5.*k],0.72*k,GOLD,true);
        d.text_scaled(&format!("E {}   {:.1}s",s.energy,s.cooldown as f32/20.),[x+244.*k,y+5.*k],0.72*k,MINT,true);
        for j in 0..9{
            let n=j as i32+1;let a=x+(4.+30.*j as f32)*k;
            let active=live.contains(&n);
            let selected=active && s.slot==n;
            d.fill([a,y+16.*k,28.*k,27.*k],if selected{0xFF542C8A}else{PANEL});
            if selected {d.fill([a,y+42.*k,28.*k,k],GOLD)}
            if active{sprite(d,s.stand,j,[a+7.*k,y+22.*k,16.*k,16.*k]);}
            let label=if active{n.to_string()}else{"-".into()};
            d.text_scaled(&label,[a+1.5*k,y+17.*k],0.65*k,if selected{GOLD}else{WHITE},true);
        }
        d.text_scaled("V Usar",[x+278.*k,y+26.*k],0.78*k,if s.cooldown>0{MUTED}else{GOLD},true);
        return
    }
    let k=((w-6.)/400.).min((h-6.)/225.).min(1.25);
    let x=(w-400.*k)*0.5;let y=(h-225.*k)*0.5;
    let rect=|a:f32,b:f32,c:f32,e:f32|[x+a*k,y+b*k,c*k,e*k];
    let label=|d:&mut dyn DrawContext,t:&str,a:f32,b:f32,len:f32,size:f32,col:u32|{
        let scale=size.min(len/(6.*t.chars().count().max(1) as f32));
        d.text_scaled(t,[x+a*k,y+b*k],scale*k,col,true)
    };
    d.fill(rect(0.,0.,400.,225.),BASE);
    d.fill(rect(0.,0.,400.,2.),0xFF7048BF);
    label(d,"ASTRA   /   HABILIDADES",11.,9.,165.,0.94,WHITE);
    label(d,if tree{"H  Poderes"}else{"H  Árvore"},272.,9.,60.,0.83,MUTED);
    label(d,"R  Fechar",340.,9.,55.,0.83,WHITE);
    d.fill(rect(11.,30.,122.,154.),0xFF382366);
    label(d,&format!("STAND   /   {:02}",s.stand),17.,36.,108.,0.72,MINT);
    label(d,if status.is_none(){"Sincronizando..."}else{name},17.,48.,109.,1.15,WHITE);
    if s.stand==7 {
        d.sprite_whole("jojomod:astra/portrait",rect(15.,59.,114.,98.),None);
    }else if s.stand>0 {
        sprite(d,s.stand,0,rect(43.,82.,58.,58.));
    }
    d.fill(rect(11.,158.,122.,26.),PANEL);
    label(d,&format!("ENERGIA    {} / 100",s.energy),17.,163.,106.,0.8,MINT);
    d.fill(rect(17.,175.,109.*s.energy as f32/100.,3.),MINT);
    let attrs=["Força","Velocidade","Defesa","Potência","Recarga","Duração"];
    for j in 0..if tree {6}else{9}{
        let n=j as i32+1;
        let a=141.+84.*(j%3) as f32;let b=30.+40.*(j/3) as f32;
        let on=!tree && s.slot==n && live.contains(&n);
        d.fill(rect(a,b,80.,36.),if on{0xFF452A73}else{PANEL});
        if on{d.fill(rect(a,b+35.,80.,1.),GOLD)}
        label(d,&n.to_string(),a+3.,b+3.,8.,0.8,if on{GOLD}else{WHITE});
        if tree{
            let level=s.levels[j];let cost=(level+1)*if j<3{2}else{4};
            let locked=j>=3 && s.levels[j-3]<3;
            label(d,&format!("{} {}",attrs[j],level),a+13.,b+5.,64.,0.8,WHITE);
            let price=if locked{format!("{} 3",attrs[j-3])}else if level>=10{"MAX".to_string()}else{format!("{} pts",cost)};
            label(d,&price,a+8.,b+21.,68.,0.8,if locked||cost>s.points{MUTED}else{MINT});
        }else if let Some(t)=list.get(j){
            if live.contains(&n){sprite(d,s.stand,j,rect(a+31.,b+3.,17.,17.));}
            if s.stand==7{
                let cost=[0,18,6,22,10,28,16,24,45][j];
                label(d,&format!("{} E",cost),a+57.,b+4.,21.,0.7,MINT);
            }
            label(d,t,a+4.,b+24.,73.,0.86,if live.contains(&n){WHITE}else{MUTED});
        }
    }
    d.fill(rect(141.,150.,248.,34.),PANEL);
    d.fill(rect(141.,150.,1.5,34.),GOLD);
    label(d,if tree{"1-6  Melhorar atributo"}else{current},148.,155.,174.,0.94,GOLD);
    let info=if tree{"Atributos avançados exigem nível 3".into()}
        else if s.stand==0{"Use uma flecha para obter um Stand".into()}
        else if s.stand==7&&s.slot==9{"Lentidão e fraqueza em até 8 blocos".into()}
        else{format!("Recarga  {:.1} s",s.cooldown as f32/20.)};
    label(d,&info,148.,170.,177.,0.75,MUTED);
    if !tree{label(d,"V  Usar",340.,163.,45.,0.92,GOLD);}
    d.fill(rect(11.,194.,378.,1.),0xFF403857);
    label(d,"Alt esq.  Alternar barra",11.,204.,128.,0.82,WHITE);
    label(d,"1-9  Selecionar",147.,204.,86.,0.82,WHITE);
    label(d,"G  Invocar",238.,204.,57.,0.82,WHITE);
    label(d,&format!("{} pontos",s.points),316.,204.,68.,0.82,MINT);
}
