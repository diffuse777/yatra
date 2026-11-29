/* Saved GNN results rendered locally: no CDN dependency. */
(function () {
  'use strict';
  var g = window.YATRA_GNN_RESULTS;
  if (!g) return;
  var C = { navy:'#10264D', blue:'#1264D8', orange:'#FF8500', green:'#16866A', red:'#C94C4C', grid:'#DDE6F3', muted:'#52647E' };
  function canvas(id, draw) {
    var el = document.getElementById(id); if (!el) return;
    var box = el.getBoundingClientRect(), ratio = window.devicePixelRatio || 1;
    var w = Math.max(280, Math.round(box.width)), h = Math.max(210, Math.round(box.height));
    el.width = w * ratio; el.height = h * ratio;
    var c = el.getContext('2d'); c.setTransform(ratio, 0, 0, ratio, 0, 0); c.clearRect(0, 0, w, h); c.fillStyle='#fff'; c.fillRect(0,0,w,h); draw(c,w,h);
  }
  function frame(c,w,h,x,y) {
    var p={l:48,r:18,t:20,b:40}; c.strokeStyle=C.grid; c.lineWidth=1;
    for(var i=0;i<=4;i++){var yy=p.t+(h-p.t-p.b)*i/4;c.beginPath();c.moveTo(p.l,yy);c.lineTo(w-p.r,yy);c.stroke();}
    c.strokeStyle=C.muted;c.beginPath();c.moveTo(p.l,p.t);c.lineTo(p.l,h-p.b);c.lineTo(w-p.r,h-p.b);c.stroke();c.fillStyle=C.muted;c.font='11px Arial';c.textAlign='center';c.fillText(x,(p.l+w-p.r)/2,h-9);c.save();c.translate(12,(p.t+h-p.b)/2);c.rotate(-Math.PI/2);c.fillText(y,0,0);c.restore();return p;
  }
  function line(c, rows, p, w, h, x0,x1,y0,y1,color) {
    if(!rows.length)return;c.strokeStyle=color;c.lineWidth=2.5;c.beginPath();rows.forEach(function(q,i){var x=p.l+(q.x-x0)/(x1-x0||1)*(w-p.l-p.r),y=h-p.b-(q.y-y0)/(y1-y0||1)*(h-p.t-p.b);i?c.lineTo(x,y):c.moveTo(x,y);});c.stroke();
  }
  function text(c,s,x,y,color){c.fillStyle=color;c.font='11px Arial';c.textAlign='left';c.fillText(s,x,y);}
  function loss(){canvas('lossChart',function(c,w,h){var p=frame(c,w,h,'Epoch','BCE loss'),r=g.training_history||[],v=[];r.forEach(function(x){v.push(x.train_loss,x.validation_loss);});var lo=Math.min.apply(null,v),hi=Math.max.apply(null,v);line(c,r.map(function(x){return{x:x.epoch,y:x.train_loss};}),p,w,h,1,r.length,lo,hi,C.blue);line(c,r.map(function(x){return{x:x.epoch,y:x.validation_loss};}),p,w,h,1,r.length,lo,hi,C.orange);text(c,'Training',p.l+6,p.t+13,C.blue);text(c,'Validation',p.l+70,p.t+13,C.orange);});}
  function curve(id, rows, xKey,yKey,xName,yName,color){canvas(id,function(c,w,h){var p=frame(c,w,h,xName,yName);line(c,rows.map(function(x){return{x:x[xKey],y:x[yKey]};}),p,w,h,0,1,0,1,color);});}
  function bars(id, rows, label){canvas(id,function(c,w,h){var p=frame(c,w,h,label,'Count'),max=Math.max.apply(null,rows.map(function(x){return x.value;}).concat([1])),space=(w-p.l-p.r)/rows.length;rows.forEach(function(x,i){var bw=Math.max(10,space-10),bh=x.value/max*(h-p.t-p.b),bx=p.l+i*space+5;c.fillStyle=x.color||C.blue;c.fillRect(bx,h-p.b-bh,bw,bh);c.fillStyle=C.navy;c.font='11px Arial';c.textAlign='center';c.fillText(x.value,bx+bw/2,h-p.b-bh-5);c.save();c.translate(bx+bw/2,h-p.b+4);c.rotate(-Math.PI/4);c.fillStyle=C.muted;c.textAlign='right';c.fillText(x.name,0,0);c.restore();});});}
  function predictions(){canvas('predictionChart',function(c,w,h){var p=frame(c,w,h,'Held-out candidate','Predicted probability'),r=g.predictions||[];r.forEach(function(x,i){var px=p.l+i/Math.max(1,r.length-1)*(w-p.l-p.r),py=h-p.b-x.predicted_connection_probability*(h-p.t-p.b);c.fillStyle=x.actual_connection_label?C.green:C.red;c.beginPath();c.arc(px,py,4,0,Math.PI*2);c.fill();});text(c,'Green = observed link · Red = sampled non-connection',p.l,p.t+13,C.muted);});}
  function embeddings(){canvas('embeddingChart',function(c,w,h){var p=frame(c,w,h,'Principal component 1','Principal component 2'),r=g.embedding_projection||[],xs=r.map(function(x){return x.x;}),ys=r.map(function(x){return x.y;}),x0=Math.min.apply(null,xs),x1=Math.max.apply(null,xs),y0=Math.min.apply(null,ys),y1=Math.max.apply(null,ys);r.forEach(function(x){var px=p.l+(x.x-x0)/(x1-x0||1)*(w-p.l-p.r),py=h-p.b-(x.y-y0)/(y1-y0||1)*(h-p.t-p.b);c.fillStyle=C.blue;c.beginPath();c.arc(px,py,4,0,Math.PI*2);c.fill();c.fillStyle=C.navy;c.font='10px Arial';c.textAlign='left';c.fillText(x.name,px+5,py-4);});});}
  function network(){canvas('networkCanvas',function(c,w,h){var info=g.graph_information||{},map=info.node_mapping||{},names=Object.keys(map).sort(function(a,b){return map[a]-map[b];}),pos={},radius=Math.min(w,h)*.34;names.forEach(function(name,i){var a=i*Math.PI*2/names.length-Math.PI/2;pos[i]={x:w/2+Math.cos(a)*radius,y:h/2+Math.sin(a)*radius,name:name};});(info.edges||[]).forEach(function(e){var a=pos[e.source_id],b=pos[e.destination_id];if(!a||!b)return;c.strokeStyle='#9ABCE9';c.lineWidth=1.1;c.beginPath();c.moveTo(a.x,a.y);c.lineTo(b.x,b.y);c.stroke();});Object.keys(pos).forEach(function(k){var p=pos[k];c.fillStyle=C.blue;c.beginPath();c.arc(p.x,p.y,5,0,Math.PI*2);c.fill();c.fillStyle=C.navy;c.font='10px Arial';c.textAlign='center';c.fillText(p.name,p.x,p.y-9);});text(c,'Observed directed service connections',14,17,C.muted);});}
  function render(){loss();curve('rocChart',(g.curve_data||{}).roc_curve||[],'false_positive_rate','true_positive_rate','False positive rate','True positive rate',C.blue);curve('prChart',(g.curve_data||{}).precision_recall_curve||[],'recall','precision','Recall','Precision',C.orange);var m=g.metrics.confusion_matrix||[[0,0],[0,0]];bars('confusionChart',[{name:'No → No',value:m[0][0],color:C.blue},{name:'No → Link',value:m[0][1],color:C.orange},{name:'Link → No',value:m[1][0],color:C.red},{name:'Link → Link',value:m[1][1],color:C.green}],'Actual / predicted');predictions();embeddings();bars('degreeChart',((g.graph_information.graph_statistics||{}).node_degree||[]).slice().sort(function(a,b){return b.degree-a.degree;}).slice(0,10).map(function(x,i){return{name:x.name,value:x.degree,color:i?C.blue:C.orange};}),'Location');network();}
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',render);else render();
  window.addEventListener('resize',render);
})();
