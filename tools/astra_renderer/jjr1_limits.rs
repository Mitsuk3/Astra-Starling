
pub fn validate_limits(model:&Model)->Result<(),String>{
    if model.nodes.len()>2048||model.animations.len()>256||model.roots.len()>2048{return Err("JJR1 limits".into())}
    let mut seen=vec![false;model.nodes.len()];
    let mut todo:Vec<_>=model.roots.iter().map(|&i|(i,0usize)).collect();
    while let Some((i,depth))=todo.pop(){
        if i>=seen.len()||seen[i]||depth>48{return Err("invalid JJR1 hierarchy".into())}
        seen[i]=true;todo.extend(model.nodes[i].children.iter().map(|&c|(c,depth+1)));
    }
    let mut count=0usize;
    for parts in model.meshes.values(){for p in parts{count=count.saturating_add(p.indices.len());}}
    if count>240_000{return Err("JJR1 mesh too large".into())}
    Ok(())
}
