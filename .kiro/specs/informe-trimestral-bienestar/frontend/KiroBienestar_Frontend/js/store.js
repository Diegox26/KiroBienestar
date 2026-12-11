(function(){
 const KEY='kirobienestar_demo_v1';
 const seed={
  dimensions:['Deporte','Salud','Cultura','Desarrollo humano'],
  types:['Jornada','Taller','Campaña','Evento','Acompañamiento'],
  coordinations:['Sistemas','Administrativa','Académica','Relaciones corporativas'],
  programs:[
   {id:1,name:'Análisis y Desarrollo de Software',coord:'Sistemas'},
   {id:2,name:'Gestión Administrativa',coord:'Administrativa'},
   {id:3,name:'Gestión Empresarial',coord:'Académica'},
   {id:4,name:'Actividad Física',coord:'Sistemas'}
  ],
  activities:[
   {id:1,name:'Jornada deportiva',objective:'Promover hábitos saludables y actividad física.',dimension:'Deporte',date:'2026-10-15',type:'Jornada',createdBy:'Demo'},
   {id:2,name:'Taller de salud mental',objective:'Fortalecer herramientas de autocuidado.',dimension:'Salud',date:'2026-09-08',type:'Taller',createdBy:'Demo'},
   {id:3,name:'Festival cultural',objective:'Promover la expresión artística.',dimension:'Cultura',date:'2026-08-20',type:'Evento',createdBy:'Demo'},
   {id:4,name:'Taller de habilidades para la vida',objective:'Desarrollar habilidades socioemocionales.',dimension:'Desarrollo humano',date:'2026-11-02',type:'Taller',createdBy:'Demo'}
  ],
  coverage:[
   {id:1,activityId:1,coord:'Sistemas',programId:1,learners:120,fichas:['3407186','3407187','3407188']},
   {id:2,activityId:2,coord:'Académica',programId:3,learners:95,fichas:['3407201','3407202']},
   {id:3,activityId:3,coord:'Administrativa',programId:2,learners:90,fichas:['3407190','3407191']},
   {id:4,activityId:4,coord:'Sistemas',programId:4,learners:60,fichas:['3407210']}
  ]
 };
 function load(){try{return JSON.parse(localStorage.getItem(KEY))||structuredClone(seed)}catch(e){return JSON.parse(JSON.stringify(seed))}}
 let data=load();
 function save(){localStorage.setItem(KEY,JSON.stringify(data))}
 function reset(){data=JSON.parse(JSON.stringify(seed));save();return data}
 window.KiroStore={
  get:()=>data,save,reset,
  nextId:(arr)=>arr.reduce((m,x)=>Math.max(m,Number(x.id)||0),0)+1,
  totalForActivity:(id)=>data.coverage.filter(c=>c.activityId===id).reduce((s,c)=>s+c.learners,0),
  coverageForActivity:(id)=>data.coverage.filter(c=>c.activityId===id),
  fichasForActivity:(id)=>data.coverage.filter(c=>c.activityId===id).reduce((s,c)=>s+c.fichas.length,0),
  program:(id)=>data.programs.find(p=>p.id===id),
  activity:(id)=>data.activities.find(a=>a.id===id)
 };
 save();
})();
