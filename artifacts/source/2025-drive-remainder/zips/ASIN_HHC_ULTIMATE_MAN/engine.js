export function selectGlyph(context){
if(context.instability) return {glyph:'G01',reason:'Stability required'};
if(context.growth) return {glyph:'G17',reason:'Growth path activated'};
return {glyph:'G19',reason:'Mirror check default'};
}