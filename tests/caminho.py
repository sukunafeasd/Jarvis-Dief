"""O Jarvis de verdade, do pedido do modelo ate a ferramenta, com interface e servidor de mentira.

Testar a peca solta nao basta: `olhar` funcionava sozinho e, no aplicativo, uma linha antes
mandava todo pedido para a camera. Aqui a chamada entra por onde o modelo entra.
"""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock,MagicMock,patch


def jarvis(player=None,modelo='models/gemini-live-1'):
    import main
    from core import acesso
    from core.action_loader import discover_actions
    from core.plugin_loader import discover_plugins
    ui=player or MagicMock()
    if player is None:ui.current_file=None
    with patch.object(acesso,'liberado',lambda:True):live=main.JarvisLive(ui)
    names={item['name'] for item in main.TOOL_DECLARATIONS};live._action_registry=discover_actions(main.BASE_DIR/'actions',names);live._plugin_registry=discover_plugins(main.BASE_DIR/'plugins',names|{item['name'] for item in live._action_registry.get_tool_declarations()})
    live.session=SimpleNamespace(send_realtime_input=AsyncMock(),send_client_content=AsyncMock(),send_tool_response=AsyncMock());live._rare_tools={};live._manual=None;return live


def dizer(live,said):live._application_context.user_text=said


def usar(live,name,said='',**args):
    """O que o modelo recebe de volta quando chama a ferramenta."""
    import main
    from google.genai import types
    from core import acesso
    if said:dizer(live,said)
    async def run():
        live._loop=asyncio.get_running_loop()
        with patch.object(acesso,'liberado',lambda:True),patch.object(main,'LIVE_MODEL','models/gemini-live-1'):return await live._answer_tool(types.FunctionCall(id='t1',name=name,args=args))
    response=asyncio.run(run()).response;result=response.get('result')
    if isinstance(result,str):
        try:result=json.loads(result)
        except ValueError:pass
    return result if isinstance(result,dict) else {'texto':result,**{key:value for key,value in response.items() if key!='result'}}
