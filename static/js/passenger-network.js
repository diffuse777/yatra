(function(){
  'use strict';
  var SVG='http://www.w3.org/2000/svg';
  function create(name,attributes){
    var element=document.createElementNS(SVG,name);
    Object.keys(attributes||{}).forEach(function(key){element.setAttribute(key,attributes[key]);});
    return element;
  }
  function cleanName(value){return String(value||'').trim().replace(/\s+/g,' ');}
  function keyFor(value){return cleanName(value).toLocaleLowerCase();}
  function routeUrl(base,date,origin,destination){
    var query=new URLSearchParams({origin:origin,destination:destination,date:date});
    return base+'?'+query.toString();
  }
  function initialise(container){
    var source=container.querySelector('[data-network-routes]');
    var canvas=container.querySelector('[data-network-canvas]');
    var selection=container.querySelector('[data-network-selection]');
    var raw=[];
    try{raw=JSON.parse(source.textContent||'[]');}catch(error){raw=[];}
    var nodesByKey=new Map();
    var edgeKeys=new Set();
    var edges=[];
    raw.forEach(function(pair){
      if(!Array.isArray(pair)||pair.length<2)return;
      var origin=cleanName(pair[0]);
      var destination=cleanName(pair[1]);
      var originKey=keyFor(origin);
      var destinationKey=keyFor(destination);
      if(!origin||!destination||originKey===destinationKey)return;
      if(!nodesByKey.has(originKey))nodesByKey.set(originKey,{key:originKey,name:origin,degree:0});
      if(!nodesByKey.has(destinationKey))nodesByKey.set(destinationKey,{key:destinationKey,name:destination,degree:0});
      var edgeKey=originKey+'\u0000'+destinationKey;
      if(edgeKeys.has(edgeKey))return;
      edgeKeys.add(edgeKey);
      nodesByKey.get(originKey).degree+=1;
      nodesByKey.get(destinationKey).degree+=1;
      edges.push({origin:originKey,destination:destinationKey,originName:origin,destinationName:destination});
    });
    if(!edges.length){
      canvas.innerHTML='<div class="ah-network-empty">No stored route connections are available for this network view.</div>';
      selection.textContent='Add valid origin and destination records to display the schematic network.';
      return;
    }
    var allNodes=Array.from(nodesByKey.values()).sort(function(a,b){return b.degree-a.degree||a.name.localeCompare(b.name);});
    var nodes=allNodes.slice(0,12);
    var allowed=new Set(nodes.map(function(node){return node.key;}));
    edges=edges.filter(function(edge){return allowed.has(edge.origin)&&allowed.has(edge.destination);}).slice(0,24);
    var adjacency=new Map(nodes.map(function(node){return [node.key,new Set()];}));
    edges.forEach(function(edge){adjacency.get(edge.origin).add(edge.destination);adjacency.get(edge.destination).add(edge.origin);});
    var remaining=new Set(nodes.map(function(node){return node.key;}));
    var components=[];
    while(remaining.size){
      var start=Array.from(remaining).sort()[0];
      var queue=[start],component=[];remaining.delete(start);
      while(queue.length){
        var current=queue.shift();component.push(nodesByKey.get(current));
        adjacency.get(current).forEach(function(next){if(remaining.has(next)){remaining.delete(next);queue.push(next);}});
      }
      component.sort(function(a,b){return b.degree-a.degree||a.name.localeCompare(b.name);});
      components.push(component);
    }
    components.sort(function(a,b){return b.length-a.length||a[0].name.localeCompare(b[0].name);});
    var positions=new Map();
    components.forEach(function(component,componentIndex){
      var area;
      if(components.length===1)area={cx:280,cy:112,rx:205,ry:78};
      else if(componentIndex===0)area={cx:180,cy:112,rx:118,ry:74};
      else{var secondaryCount=components.length-1;area={cx:430,cy:224*(componentIndex-.5)/secondaryCount,rx:82,ry:Math.min(54,92/secondaryCount)};}
      if(component.length===1){positions.set(component[0].key,{x:area.cx,y:area.cy});return;}
      if(component.length===2){
        var pair=component.slice().sort(function(a,b){return a.name.localeCompare(b.name);});
        positions.set(pair[0].key,{x:area.cx,y:area.cy-area.ry*.62});
        positions.set(pair[1].key,{x:area.cx,y:area.cy+area.ry*.62});
        return;
      }
      positions.set(component[0].key,{x:area.cx,y:area.cy});
      component.slice(1).sort(function(a,b){return a.name.localeCompare(b.name);}).forEach(function(node,index,array){
        var angle=(-Math.PI/2)+(Math.PI*2*index/array.length);
        positions.set(node.key,{x:area.cx+Math.cos(angle)*area.rx,y:area.cy+Math.sin(angle)*area.ry});
      });
    });
    // Anchor the requested real cities to a familiar left-to-right reading
    // order. This is still a schematic view and does not claim geography.
    var compact=container.getBoundingClientRect().width<420;
    var diagramWidth=compact?360:560;
    function sx(value){return compact?value*360/560:value;}
    var schematicPositions=new Map([
      ['bengaluru',{x:70,y:28,lx:70,ly:14,anchor:'middle'}],
      ['coimbatore',{x:48,y:82,lx:48,ly:67,anchor:'middle'}],
      ['salem',{x:155,y:61,lx:155,ly:45,anchor:'middle'}],
      ['chennai',{x:507,y:27,lx:507,ly:13,anchor:'middle'}],
      ['villupuram',{x:467,y:67,lx:467,ly:52,anchor:'middle'}],
      ['trichy',{x:410,y:103,lx:430,ly:106,anchor:'start'}],
      ['madurai',{x:280,y:116,lx:300,ly:120,anchor:'start'}],
      ['tirumangalam',{x:280,y:148,lx:300,ly:152,anchor:'start'}],
      ['t. kalupatti',{x:280,y:180,lx:300,ly:184,anchor:'start'}],
      ['krishnankovil',{x:280,y:212,lx:300,ly:216,anchor:'start'}],
      ['srivilliputhur',{x:280,y:244,lx:300,ly:248,anchor:'start'}],
      ['rajapalayam',{x:280,y:276,lx:300,ly:280,anchor:'start'}]
    ]);
    schematicPositions.forEach(function(point,key){
      if(allowed.has(key))positions.set(key,{x:sx(point.x),y:point.y,lx:sx(point.lx),ly:point.ly,anchor:point.anchor});
    });
    var svg=create('svg',{viewBox:'0 0 '+diagramWidth+' 300',role:'img','aria-labelledby':'network-title network-desc'});
    var title=create('title',{id:'network-title'});title.textContent='Stored transport route network';svg.appendChild(title);
    var desc=create('desc',{id:'network-desc'});desc.textContent='A schematic, non-geographic diagram of real directed connections between transport cities.';svg.appendChild(desc);
    var defs=create('defs');
    var marker=create('marker',{id:'network-arrow',viewBox:'0 0 10 10',refX:'8',refY:'5',markerWidth:'5',markerHeight:'5',orient:'auto-start-reverse'});
    marker.appendChild(create('path',{d:'M 0 0 L 10 5 L 0 10 z',fill:'#ff8500'}));defs.appendChild(marker);svg.appendChild(defs);
    var visualEdges=[];
    var visualEdgeMap=new Map();
    edges.forEach(function(edge){
      var pairKey=[edge.origin,edge.destination].sort().join('\u0000');
      var visual=visualEdgeMap.get(pairKey);
      if(!visual){
        visual={origin:edge.origin,destination:edge.destination,originName:edge.originName,destinationName:edge.destinationName,directions:[edge]};
        visualEdgeMap.set(pairKey,visual);visualEdges.push(visual);
      }else visual.directions.push(edge);
    });
    var edgeGroups=[];
    visualEdges.forEach(function(edge,index){
      var start=positions.get(edge.origin),end=positions.get(edge.destination);
      var midpointX=(start.x+end.x)/2,midpointY=(start.y+end.y)/2;
      var dx=end.x-start.x,dy=end.y-start.y,length=Math.max(Math.hypot(dx,dy),1);
      var curve=(index%2===0?1:-1)*Math.min(22,length*.08);
      var controlX=midpointX-(dy/length)*curve,controlY=midpointY+(dx/length)*curve;
      var d='M '+start.x+' '+start.y+' Q '+controlX+' '+controlY+' '+end.x+' '+end.y;
      var link=create('a',{href:routeUrl(container.dataset.searchUrl,container.dataset.date,edge.originName,edge.destinationName),class:'ah-network-route-group',tabindex:'0','aria-label':edge.originName+' to '+edge.destinationName+' timetable'});
      link.dataset.origin=edge.origin;link.dataset.destination=edge.destination;
      var routeAttributes={d:d,class:'ah-network-route','marker-end':'url(#network-arrow)'};
      if(edge.directions.some(function(direction){return direction.origin===edge.destination&&direction.destination===edge.origin;}))routeAttributes['marker-start']='url(#network-arrow)';
      link.appendChild(create('path',routeAttributes));
      link.appendChild(create('path',{d:d,class:'ah-network-route-hit'}));
      svg.appendChild(link);edgeGroups.push(link);
    });
    var stationGroups=[];
    function connectedKeys(key){
      var result=new Set([key]);edges.forEach(function(edge){if(edge.origin===key)result.add(edge.destination);if(edge.destination===key)result.add(edge.origin);});return result;
    }
    function showStation(node){
      var connected=edges.filter(function(edge){return edge.origin===node.key||edge.destination===node.key;});
      var related=connectedKeys(node.key);
      stationGroups.forEach(function(group){group.classList.toggle('is-active',group.dataset.key===node.key);group.classList.toggle('is-muted',!related.has(group.dataset.key));});
      edgeGroups.forEach(function(group){var active=group.dataset.origin===node.key||group.dataset.destination===node.key;group.classList.toggle('is-active',active);group.classList.toggle('is-muted',!active);});
      selection.replaceChildren();
      var heading=document.createElement('strong');heading.textContent=node.name;selection.appendChild(heading);
      if(!connected.length){selection.appendChild(document.createTextNode(' has no displayed connections in this overview.'));return;}
      selection.appendChild(document.createTextNode(' connects '));
      connected.forEach(function(edge,index){
        if(index)selection.appendChild(document.createTextNode(' · '));
        var other=edge.origin===node.key?edge.destinationName:edge.originName;
        var direction=edge.origin===node.key?'to ':'from ';
        var link=document.createElement('a');
        link.href=routeUrl(container.dataset.searchUrl,container.dataset.date,edge.originName,edge.destinationName);
        link.textContent=direction+other;
        selection.appendChild(link);
      });
      selection.appendChild(document.createTextNode('.'));
    }
    nodes.forEach(function(node){
      var point=positions.get(node.key);
      var group=create('g',{class:'ah-network-station',tabindex:'0',role:'button','aria-label':node.name+' station. Show available connections.'});
      group.dataset.key=node.key;
      group.appendChild(create('circle',{cx:point.x,cy:point.y,r:'10',class:'station-halo'}));
      group.appendChild(create('circle',{cx:point.x,cy:point.y,r:'7',class:'station-dot'}));
      var label=create('text',{x:point.lx||point.x,y:point.ly||point.y+(point.y<135?-18:24),'text-anchor':point.anchor||'middle'});label.textContent=node.name;group.appendChild(label);
      group.addEventListener('mouseenter',function(){showStation(node);});
      group.addEventListener('focus',function(){showStation(node);});
      group.addEventListener('click',function(){showStation(node);});
      group.addEventListener('keydown',function(event){if(event.key==='Enter'||event.key===' '){event.preventDefault();showStation(node);}});
      svg.appendChild(group);stationGroups.push(group);
    });
    canvas.replaceChildren(svg);
    selection.textContent='Showing '+nodes.length+' stations and '+edges.length+' real directed connections. Select a station to explore.';
  }
  document.querySelectorAll('[data-network]').forEach(initialise);
}());
