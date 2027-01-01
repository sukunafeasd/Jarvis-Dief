// Quem decide a hora e o icone e o aplicativo (core/icones_cena.py); aqui so se mostra.
// Cor propria de alguns assuntos; o resto usa a cor do tema.
export const CORES={'heart-pulse':'#ff4d6d','battery-charging':'#4dffa0',dumbbell:'#ff9a3d',banknote:'#5df08a','chart-line':'#5df08a',sun:'#ffc24a','cloud-lightning':'#b18cff',snowflake:'#c4f2ff',thermometer:'#ff8a4d','triangle-alert':'#ff5a5a','shield-check':'#4dffb8',brain:'#ff8fc4',music:'#ff7ad9',hammer:'#ff9a3d',rocket:'#ff8a4d',gift:'#ff7ad9',trophy:'#ffd24a',lightbulb:'#ffe07a',utensils:'#ffb36b',coffee:'#e0a86a','alarm-clock':'#ffcb5c','calendar-check':'#ffcb5c','list-todo':'#7dffb4',newspaper:'#b9c4ff',film:'#ff6b81','gamepad-2':'#b18cff',house:'#ffc27a',moon:'#c9c4ff',umbrella:'#6cc4ff'};
export class Topics{
  constructor(icons){this.icons=icons;}
  run(list){for(const [name,data] of list||[]){if(name==='show')this.icons.show(data);else if(name==='measure')this.icons.measure(data.id,data.value);else if(name==='resolve')this.icons.resolve(data.id,data.state,data.detail);else if(name==='hide')this.icons.hide(data.id);}}
}
