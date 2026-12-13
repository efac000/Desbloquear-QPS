name = "QPS 1.0.8 — QA automático (NÃO PUBLICAR)"
description = "Fixture isolada. Exige autorização, sessão e ator exatos. Somente Hospedar jogo descartável."
author = "café / DST MODS"
version = "0.1.0"
api_version = 10
dst_compatible = true
all_clients_require_mod = true
client_only_mod = false
server_only_mod = false
configuration_options = {
    {name="armed", label="Autorizar QA descartável", options={{description="Não",data=false},{description="Sim",data=true}}, default=false},
    {name="title", label="Título exato DSTQA", options={{description="Não configurado",data="UNSET"}}, default="UNSET"},
    {name="session", label="Sessão autorizada", options={{description="Não configurada",data="UNSET"}}, default="UNSET"},
    {name="actor", label="Ator QA autorizado", options={{description="Não configurado",data="UNSET"}}, default="UNSET"},
}
