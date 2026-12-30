// Bảng tính Excel "Bcons_Riverside_Bang_Tinh_Vay" dựng lại trên web (3 sheet, cùng công thức).
// Ô "Số tiền vay" bị khóa tới khi khách để lại họ tên + SĐT + loại căn (gửi về Google Sheet).
(function(){
  var root=document.getElementById('xl'); if(!root) return;
  var KEY='primebds_bcr_loan_unlock';
  var P={amount:1e9, n1:300, sup:18, grace:36, r1:12.5, r2:12.5, n2:300, fixm:24, rf:6.9, r2b:12.5};
  var unlocked=false;
  var num=function(n){return Math.round(n).toLocaleString('vi-VN');};
  var pct=function(r){return (+r).toLocaleString('vi-VN',{maximumFractionDigits:2})+'%';};
  var L='ABCDEFGHIJ';

  // ---------- công thức (giống file Excel) ----------
  function sheet1(){
    var A=P.amount,n=P.n1,s=P.sup,g=P.grace,rows=[],bal=A;
    for(var m=1;m<=n;m++){
      var pr=m<=g?0:Math.min(bal,A/(n-g)), r=(m<=s?P.r1:P.r2)/100,
          cdt=m<=s?bal*r/12:0, it=m<=s?0:bal*r/12;
      rows.push({m:m,y:Math.ceil(m/12),ph:m<=s?'Ân hạn gốc + lãi':(m<=g?'Ân hạn gốc':'Trả gốc + lãi'),
        open:bal,pr:pr,r:r,cdt:cdt,it:it,tot:pr+it,close:bal-pr});
      bal-=pr;
    }
    return rows;
  }
  function sheet2(){
    var A=P.amount,n=P.n2,rows=[],bal=A;
    for(var m=1;m<=n;m++){
      var pr=Math.min(bal,A/n), r=(m<=P.fixm?P.rf:P.r2b)/100, it=bal*r/12;
      rows.push({m:m,y:Math.ceil(m/12),ph:m<=P.fixm?'Lãi cố định':'Lãi thả nổi',open:bal,pr:pr,r:r,it:it,tot:pr+it,close:bal-pr});
      bal-=pr;
    }
    return rows;
  }
  var sum=function(a,k){return a.reduce(function(t,x){return t+x[k];},0);};
  var at=function(a,i){return a[Math.min(Math.max(i,0),a.length-1)]||{tot:0,pr:0,close:0};};

  // ---------- khung bảng ----------
  function colHead(cols){var h='<tr class="xl-cols"><th class="rn"></th>';for(var i=0;i<cols;i++)h+='<th>'+L[i]+'</th>';return h+'</tr>';}
  function row(rn,cells,cls){return '<tr'+(cls?' class="'+cls+'"':'')+'><th class="rn">'+rn+'</th>'+cells+'</tr>';}
  function td(v,cls,span){return '<td'+(cls?' class="'+cls+'"':'')+(span>1?' colspan="'+span+'"':'')+'>'+v+'</td>';}
  function inp(key,unit,lockable){
    var dis=lockable&&!unlocked?' disabled':'';
    var v=key==='amount'?num(P.amount):String(P[key]).replace('.',',');
    return '<td class="in'+(lockable?' lockable':'')+'"><input data-k="'+key+'" inputmode="decimal" value="'+v+'"'+dis+' aria-label="'+key+'">'+
      (lockable?'<span class="lk" title="Điền thông tin phía trên để mở khóa">🔒</span>':'')+'</td>';
  }
  function param(rn,label,key,note,cols,lockable){return row(rn,td(label,'lbl',4)+inp(key,'',lockable)+td(note,'nt',cols-5));}
  function out(rn,label,id,cols){return row(rn,td(label,'lbl',4)+td('','v" id="'+id,1)+td('đồng','nt',cols-5));}

  function build(){
    // Sheet 1
    var c=10,h='<table class="xl-t">'+colHead(c);
    h+=row(1,td('BCONS RIVERSIDE – BẢNG TÍNH TIỀN VAY NGÂN HÀNG','ti',c));
    h+=row(2,td('Ô nền vàng chữ xanh = thông số nhập, có thể sửa; toàn bảng tự tính lại.','no',c));
    h+=row(3,td('THÔNG SỐ KHOẢN VAY','sec',c));
    h+=param(4,'Số tiền vay','amount','đồng',c,true);
    h+=param(5,'Thời gian vay (tháng)','n1','<span id="s1-yrs"></span>',c);
    h+=param(6,'Ân hạn lãi – CĐT trả lãi thay (tháng)','sup','Khách không trả lãi, không trả gốc',c);
    h+=param(7,'Ân hạn nợ gốc (tháng)','grace','Sau ân hạn lãi đến hết tháng này khách chỉ trả lãi',c);
    h+=param(8,'Lãi suất NH trong thời gian ân hạn lãi (%)','r1','Giả định – CĐT trả, không ảnh hưởng tiền khách trả',c);
    h+=param(9,'Lãi suất dự kiến sau ân hạn lãi (%)','r2','Dự kiến (thả nổi), thực tế theo ngân hàng',c);
    h+=row(10,td('','',c));
    h+=row(11,td('TÓM TẮT','sec',c));
    h+=out(12,'<span id="s1-l12"></span>','s1-12',c);
    h+=out(13,'<span id="s1-l13"></span>','s1-13',c);
    h+=out(14,'Tháng đầu tiên trả gốc + lãi (cao nhất)','s1-14',c);
    h+=out(15,'Gốc trả đều mỗi tháng (sau ân hạn gốc)','s1-15',c);
    h+=out(16,'Tổng lãi CĐT hỗ trợ thay khách','s1-16',c);
    h+=out(17,'Tổng lãi khách phải trả','s1-17',c);
    h+=out(18,'Tổng tiền khách trả (gốc + lãi) cả kỳ vay','s1-18',c);
    h+=row(19,td('LỊCH TRẢ NỢ CHI TIẾT HÀNG THÁNG (đơn vị: đồng)','sec',c));
    h+=row(20,['Tháng','Năm','Giai đoạn','Dư nợ đầu kỳ','Gốc trả','Lãi suất/năm','CĐT hỗ trợ lãi','Lãi khách trả','Tổng khách trả','Dư nợ cuối kỳ'].map(function(x){return td(x,'hd');}).join(''));
    h+='<tbody id="s1-body"></tbody></table>';
    document.getElementById('xl-s1').innerHTML=h;

    // Sheet 2
    c=9;h='<table class="xl-t">'+colHead(c);
    h+=row(1,td('VAY CỐ ĐỊNH <span id="s2-rf"></span> – <span id="s2-fy"></span>, GỐC TRẢ ĐỀU <span id="s2-ny"></span>','ti',c));
    h+=row(2,td('Ô nền vàng chữ xanh = thông số nhập, có thể sửa; toàn bảng tự tính lại.','no',c));
    h+=row(3,td('THÔNG SỐ KHOẢN VAY','sec',c));
    h+=param(4,'Số tiền vay','amount','đồng',c,true);
    h+=param(5,'Thời gian vay (tháng)','n2','<span id="s2-yrs"></span>',c);
    h+=param(6,'Thời gian cố định lãi suất (tháng)','fixm','<span id="s2-fyn"></span>',c);
    h+=param(7,'Lãi suất cố định (%)','rf','Ưu đãi cố định',c);
    h+=param(8,'Lãi suất dự kiến sau cố định (%)','r2b','Dự kiến (thả nổi), thực tế theo ngân hàng',c);
    h+=row(9,td('','',c));
    h+=row(10,td('TÓM TẮT','sec',c));
    h+=out(11,'Trả tháng 1 (lãi cố định)','s2-11',c);
    h+=out(12,'Trả tháng cuối giai đoạn cố định','s2-12',c);
    h+=out(13,'Trả tháng đầu tiên sau thả nổi (cao nhất)','s2-13',c);
    h+=out(14,'Gốc trả đều mỗi tháng','s2-14',c);
    h+=out(15,'Tổng lãi phải trả','s2-15',c);
    h+=out(16,'Tổng tiền trả (gốc + lãi) cả kỳ vay','s2-16',c);
    h+=row(17,td('','',c));
    h+=row(18,td('LỊCH TRẢ NỢ CHI TIẾT HÀNG THÁNG (đơn vị: đồng)','sec',c));
    h+=row(19,['Tháng','Năm','Giai đoạn','Dư nợ đầu kỳ','Gốc trả','Lãi suất/năm','Lãi phải trả','Tổng trả','Dư nợ cuối kỳ'].map(function(x){return td(x,'hd');}).join(''));
    h+='<tbody id="s2-body"></tbody></table>';
    document.getElementById('xl-s2').innerHTML=h;

    // Sheet 3
    document.getElementById('xl-s3').innerHTML='<table class="xl-t"><thead>'+colHead(8)+'</thead><tbody id="s3-body"></tbody></table>';

    root.querySelectorAll('input[data-k]').forEach(function(i){
      i.addEventListener('input',function(){
        var k=i.dataset.k,v=parseFloat(i.value.replace(/\./g,k==='amount'?'':'.').replace(',','.'));
        if(k==='amount')v=parseFloat(i.value.replace(/[^\d]/g,''));
        if(!(v>=0))return;
        P[k]=v;
        root.querySelectorAll('input[data-k="'+k+'"]').forEach(function(o){if(o!==i)o.value=i.value;});
        calc();
      });
      if(i.dataset.k==='amount')i.addEventListener('blur',function(){i.value=num(P.amount);root.querySelectorAll('input[data-k=amount]').forEach(function(o){o.value=num(P.amount);});});
    });
    root.querySelectorAll('td.lockable').forEach(function(t){t.addEventListener('click',function(){
      if(unlocked)return;var g=document.getElementById('l-gate');g.scrollIntoView({behavior:'smooth',block:'center'});
      setTimeout(function(){g.elements['name'].focus({preventScroll:true});},500);});});
  }

  function clampP(){
    P.n1=Math.min(Math.max(Math.round(P.n1)||1,12),420);P.n2=Math.min(Math.max(Math.round(P.n2)||1,12),420);
    P.sup=Math.min(Math.max(Math.round(P.sup)||0,0),P.n1-1);P.grace=Math.min(Math.max(Math.round(P.grace)||0,P.sup),P.n1-1);
    P.fixm=Math.min(Math.max(Math.round(P.fixm)||0,0),P.n2);
  }
  var set=function(id,v){var e=document.getElementById(id);if(e)e.innerHTML=v;};
  var yrs=function(m){return (m%12?(m/12).toLocaleString('vi-VN',{maximumFractionDigits:1}):m/12)+' năm';};

  function calc(){
    clampP();
    var a=sheet1(),b=sheet2(),h,i;
    // Sheet 1
    set('s1-yrs',yrs(P.n1));
    set('s1-l12','Tháng 1 → '+(P.sup?'hết ân hạn lãi':'1')+': khách trả mỗi tháng');
    set('s1-l13','Tháng '+(P.sup+1)+' → '+P.grace+': khách trả mỗi tháng (chỉ lãi)');
    set('s1-12',num(at(a,0).tot));set('s1-13',num(at(a,P.sup).tot));set('s1-14',num(at(a,P.grace).tot));
    set('s1-15',num(at(a,P.grace).pr));set('s1-16',num(sum(a,'cdt')));set('s1-17',num(sum(a,'it')));set('s1-18',num(sum(a,'tot')));
    h='';for(i=0;i<a.length;i++){var r=a[i];
      h+=row(21+i,td(r.m,'c')+td(r.y,'c')+td(r.ph,'ph p'+(r.m<=P.sup?0:r.m<=P.grace?1:2))+td(num(r.open))+td(num(r.pr))+td(pct(r.r*100),'c')+td(num(r.cdt))+td(num(r.it))+td(num(r.tot),'b')+td(num(r.close)),i%2?'z':'');}
    h+=row(21+a.length,td('TỔNG','b',4)+td(num(sum(a,'pr')),'b')+td('')+td(num(sum(a,'cdt')),'b')+td(num(sum(a,'it')),'b')+td(num(sum(a,'tot')),'b')+td(''),'tot');
    document.getElementById('s1-body').innerHTML=h;
    // Sheet 2
    set('s2-rf',pct(P.rf));set('s2-fy',yrs(P.fixm));set('s2-ny',yrs(P.n2).toUpperCase());set('s2-yrs',yrs(P.n2)+' – gốc chia đều '+P.n2+' tháng');set('s2-fyn',yrs(P.fixm));
    set('s2-11',num(at(b,0).tot));set('s2-12',num(at(b,P.fixm-1).tot));set('s2-13',num(at(b,P.fixm).tot));
    set('s2-14',num(at(b,0).pr));set('s2-15',num(sum(b,'it')));set('s2-16',num(sum(b,'tot')));
    h='';for(i=0;i<b.length;i++){var q=b[i];
      h+=row(20+i,td(q.m,'c')+td(q.y,'c')+td(q.ph,'ph p'+(q.m<=P.fixm?0:2))+td(num(q.open))+td(num(q.pr))+td(pct(q.r*100),'c')+td(num(q.it))+td(num(q.tot),'b')+td(num(q.close)),i%2?'z':'');}
    h+=row(20+b.length,td('TỔNG','b',4)+td(num(sum(b,'pr')),'b')+td('')+td(num(sum(b,'it')),'b')+td(num(sum(b,'tot')),'b')+td(''),'tot');
    document.getElementById('s2-body').innerHTML=h;
    // Sheet 3
    var Y=Math.ceil(Math.max(P.n1,P.n2)/12),B=0,E=0,H=0;
    h=row(1,td('SO SÁNH TIỀN TRẢ THEO NĂM (đơn vị: đồng)','ti',8))+row(2,td('','',8))+
      row(3,['Năm','Bcons – tổng trả/năm','Bcons – TB/tháng','Bcons – dư nợ cuối năm','Vay '+pct(P.rf)+' – tổng trả/năm','Vay '+pct(P.rf)+' – TB/tháng','Vay '+pct(P.rf)+' – dư nợ cuối năm','Chênh lệch/năm (Bcons – '+pct(P.rf)+')'].map(function(x){return td(x,'hd');}).join(''));
    for(var y=1;y<=Y;y++){
      var ba=a.filter(function(x){return x.y===y;}),bb=b.filter(function(x){return x.y===y;});
      var sb=sum(ba,'tot'),se=sum(bb,'tot'),d=sb-se;B+=sb;E+=se;H+=d;
      var cb=y*12<=a.length?a[y*12-1].close:0,ce=y*12<=b.length?b[y*12-1].close:0;
      h+=row(3+y,td(y,'c')+td(num(sb))+td(num(sb/12))+td(num(cb))+td(num(se))+td(num(se/12))+td(num(ce))+td(num(d),d<0?'neg':'pos'),y%2?'':'z');
    }
    h+=row(4+Y,td('TỔNG','b c')+td(num(B),'b')+td('')+td('')+td(num(E),'b')+td('')+td('')+td(num(H),'b '+(H<0?'neg':'pos')),'tot');
    h+=row(5+Y,td('','',8));
    h+=row(6+Y,td('Ghi chú: Lãi tính theo dư nợ giảm dần, lãi tháng = dư nợ đầu kỳ × lãi suất năm / 12. Lãi suất '+pct(P.r2)+' sau ưu đãi là dự kiến; số thực tế phụ thuộc ngân hàng.','no',8));
    document.getElementById('s3-body').innerHTML=h;
  }

  // ---------- chuyển sheet ----------
  root.querySelectorAll('[data-sh]').forEach(function(b){b.addEventListener('click',function(){
    root.querySelectorAll('[data-sh]').forEach(function(x){x.classList.toggle('on',x===b);});
    for(var k=1;k<=3;k++)document.getElementById('xl-s'+k).hidden=(String(k)!==b.dataset.sh);
  });});

  // ---------- khóa / mở ô Số tiền vay ----------
  function unlock(){
    unlocked=true;root.classList.add('open');
    root.querySelectorAll('input[data-k=amount]').forEach(function(i){i.disabled=false;});
    var g=document.getElementById('l-gate');if(g)g.hidden=true;
    var ok=document.getElementById('l-ok');if(ok)ok.hidden=false;
  }
  build();calc();
  try{if(localStorage.getItem(KEY))unlock();}catch(_){}
  var gate=document.getElementById('l-gate');
  if(gate){
    var err=document.getElementById('l-err'),fN=gate.elements['name'],fP=gate.elements['phone'],fU=gate.elements['unit'];
    gate.addEventListener('submit',function(e){
      e.preventDefault();
      if(gate.elements['website'].value)return;                        // ô chống spam
      var name=fN.value.trim(),phone=fP.value.replace(/[\s.\-]/g,'');
      [fN,fP,fU].forEach(function(x){x.classList.remove('bad');});
      var bad=[];
      if(name.length<2){bad.push('họ tên');fN.classList.add('bad');}
      if(!/^(0|\+?84)\d{9}$/.test(phone)){bad.push('số điện thoại (10 số)');fP.classList.add('bad');}
      if(!fU.value){bad.push('loại căn quan tâm');fU.classList.add('bad');}
      if(bad.length){err.textContent='Anh/chị vui lòng nhập '+bad.join(', ')+'.';return;}
      err.textContent='';
      var btn=gate.querySelector('button'),lbl=btn.textContent;btn.disabled=true;btn.textContent='Đang mở khóa...';
      var A=window.AGENT||{};
      var d={time:new Date().toLocaleString('vi-VN'),name:name,phone:phone,project:'Bcons Riverside (Q.8)',unit:fU.value,
             need:'Mở khóa bảng tính vay ngân hàng (nhập số tiền vay)',page:document.title+' · Bảng tính vay'};
      var done=function(){btn.disabled=false;btn.textContent=lbl;try{localStorage.setItem(KEY,'1');}catch(_){}unlock();
        var i=root.querySelector('#xl-s1 input[data-k=amount]');document.getElementById('xl').scrollIntoView({behavior:'smooth',block:'start'});
        setTimeout(function(){i.focus({preventScroll:true});i.select();},600);};
      if(window.primeLead)window.primeLead(d);
      if(A.leadEndpoint){fetch(A.leadEndpoint,{method:'POST',mode:'no-cors',body:new URLSearchParams(d)}).then(done,done);}else done();
    });
  }
})();
