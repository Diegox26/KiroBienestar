/* Adaptador temporal: hoy usa localStorage; al integrar FastAPI se reemplazarán estas funciones por fetch(). */
window.KiroAPI={
 async listActivities(){return KiroStore.get().activities},
 async createActivity(payload){const d=KiroStore.get();const item={...payload,id:KiroStore.nextId(d.activities)};d.activities.push(item);KiroStore.save();return item},
 async updateActivity(id,payload){const d=KiroStore.get();const i=d.activities.findIndex(x=>x.id===Number(id));if(i<0)throw Error('Actividad no encontrada');d.activities[i]={...d.activities[i],...payload};KiroStore.save();return d.activities[i]},
 async deleteActivity(id){const d=KiroStore.get();d.activities=d.activities.filter(x=>x.id!==Number(id));d.coverage=d.coverage.filter(x=>x.activityId!==Number(id));KiroStore.save()},
 async createCoverage(payload){const d=KiroStore.get();if(d.coverage.some(x=>x.activityId===payload.activityId&&x.programId===payload.programId))throw Error('Ya existe una cobertura para esa actividad y programa. Edita el registro existente.');const item={...payload,id:KiroStore.nextId(d.coverage)};d.coverage.push(item);KiroStore.save();return item},
 async updateCoverage(id,payload){const d=KiroStore.get();const i=d.coverage.findIndex(x=>x.id===Number(id));if(i<0)throw Error('Registro no encontrado');d.coverage[i]={...d.coverage[i],...payload};KiroStore.save();return d.coverage[i]},
 async deleteCoverage(id){const d=KiroStore.get();d.coverage=d.coverage.filter(x=>x.id!==Number(id));KiroStore.save()}
};
