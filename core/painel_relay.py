"""Connect the shared Panel account to the optional remote chat."""
import asyncio
import json
from secrets import token_hex
from uuid import uuid4

from core import cofre, local_data
from core.conta_painel import account
from core.painel_api import PanelClient, PanelError
from core.release_identity import VERSION
from memory.config_manager import load_api_keys


def device_identity(reset=False):
    path = local_data.data_file("painel-device.bin")
    if not reset:
        try:
            return json.loads(cofre.read(path))
        except FileNotFoundError:
            pass
    identity = {"id": uuid4().hex, "key": token_hex(32)}
    cofre.write(path, json.dumps(identity).encode("utf-8"))
    return identity


def backup_now(cloud):
    with cloud.lock:
        if not cloud.estado()["ligada"]:
            return False, "O backup está desativado nas Conexões do Jarvis."
        cloud._sent = 0.
        cloud.state["pendente"] = True
        saved = cloud.sincronizar()
        if not saved["mandou"]:
            return False, "O Jarvis não conseguiu salvar a atualização da cópia."
        return True, ("Cópia privada atualizada. " + ("O cofre deste computador está desbloqueado."
            if cloud.estado()["pin"] else "Desbloqueie o PIN no EXE para sincronizar as conexões protegidas."))


class PanelRelay:
    def __init__(self, jarvis):
        self.jarvis = jarvis
        self.client = PanelClient()
        self.pending = None
        self.result = None
        self.active = None

    def receive(self, text):
        """Only publish the response to the same remote turn, never the local conversation."""
        if not self.pending:
            return
        serial, text_sent, reply = self.pending
        context = self.jarvis.ui.ultron_user_context()
        if context["serial"] == serial and context["text"] == text_sent and not reply.done():
            reply.set_result(str(text)[:3500])

    async def dispatch(self, text):
        jarvis = self.jarvis
        if not jarvis.session:
            return False, "A IA está desconectada neste computador."
        if jarvis._response_busy():
            return False, "O Jarvis estava ocupado neste computador. Tente novamente em instantes."
        context = jarvis.ui.ultron_user_context()
        reply = asyncio.get_running_loop().create_future()
        self.pending = (context["serial"] + 1, text, reply)
        try:
            jarvis.ui.write_log("SYS: Comando recebido pelo Painel Dief.")
            accepted = await asyncio.wait_for(jarvis._handle_text_command(text, remote=True), timeout=20)
            if not accepted:
                return False, "Este computador não aceitou o comando."
            try:
                return True, await asyncio.wait_for(reply, timeout=60)
            except asyncio.TimeoutError:
                return False, "O comando chegou ao Jarvis, mas não houve resposta confirmada. Confira o EXE antes de repetir."
        finally:
            self.pending = None

    async def execute(self, job, cloud, identity, owner, allow_chat):
        canceled = False
        try:
            if job["kind"] == "backup":
                success, detail = await asyncio.to_thread(backup_now, cloud)
            elif allow_chat:
                success, detail = await self.dispatch(job["text"])
            else:
                success, detail = False, "O chat remoto foi desativado no Jarvis."
        except asyncio.CancelledError:
            success, detail, canceled = False, "Cancelamento recebido. Ações já executadas continuam valendo.", True
        except (PanelError, ValueError) as error:
            success, detail = False, str(error)
        except Exception:
            success, detail = False, "O Jarvis interrompeu a tarefa. Confira a atividade no EXE."
        self.result = (owner, {**identity, "job": job["id"], "success": success,
                               "canceled": canceled, "detail": detail})
        self.active = None

    def cancel_active(self):
        if self.pending:
            serial, prompt, _ = self.pending
            context = self.jarvis.ui.ultron_user_context()
            if serial == context["serial"] and prompt == context["text"]:
                self.jarvis.interrupt()
        if self.active:
            self.active[2].cancel()

    async def run(self):
        from core import acesso, conexoes, nuvem

        while True:
            current = account()
            if current.connected and acesso.liberado():
                try:
                    identity = await asyncio.to_thread(device_identity)
                    cloud = nuvem.nuvem()
                    token = current.token
                    owner_id = current.identifier
                    if self.result:
                        owner, result = self.result
                        if owner == owner_id:
                            await asyncio.to_thread(self.client.call, "POST", "/jarvis/device/result", token, result, (4, 7))
                        self.result = None
                    flags = await asyncio.to_thread(load_api_keys)
                    cloud_state = await asyncio.to_thread(cloud.estado)
                    services = await asyncio.to_thread(
                        lambda: {item["id"]: item["estado"] == "ligada" for item in conexoes.ligadas()
                                 if not item["id"].startswith("p_")}
                    )
                    data = {
                        **identity, "version": VERSION, "remote": bool(flags.get("painel_remote_chat")),
                        "backup": cloud_state["ligada"], "pin_unlocked": cloud_state["pin"],
                        "connections": services, "can_claim": self.active is None,
                        "active_job": self.active[0] if self.active else None,
                    }
                    status, _ = await asyncio.to_thread(self.client.call, "POST", "/jarvis/device/tick", token, data, (4, 7))
                    if status.get("cancel_active") and self.active:
                        self.cancel_active()
                    job = status.get("job")
                    if job and not self.active and current.connected and current.token == token:
                        task = asyncio.create_task(self.execute(job, cloud, identity, owner_id, data["remote"]))
                        self.active = (job["id"], owner_id, task)
                except (PanelError, OSError, ValueError):
                    pass
            await asyncio.sleep(5 if self.active else 9)
