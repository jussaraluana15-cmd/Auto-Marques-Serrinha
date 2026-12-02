const cabecalho = document.querySelector('header');
if (cabecalho) {
  const ajustarAlturaCabecalho = () => {
    document.documentElement.style.setProperty('--altura-cabecalho', `${cabecalho.getBoundingClientRect().height}px`);
  };
  ajustarAlturaCabecalho();
  new ResizeObserver(ajustarAlturaCabecalho).observe(cabecalho);
}

const formulario = document.getElementById('formAgendamento');
if (formulario) {
  let enviando = false;

  formulario.addEventListener('submit', async function (e) {
    e.preventDefault();
    if (enviando) return;

    const placa = document.getElementById('placa').value.trim().toUpperCase();
    if (!/^[A-Z0-9]{7}$/.test(placa)) {
      alert('A placa deve conter 7 letras ou números.');
      return;
    }

    const novoAgendamento = {
      nome_cliente: document.getElementById('nome_cliente').value.trim(),
      telefone: document.getElementById('telefone').value.trim(),
      email: document.getElementById('email').value.trim(),
      veiculo: document.getElementById('veiculo').value.trim(),
      placa: placa,
      servico: document.getElementById('servico').value,
      data_agendamento: document.getElementById('data_agendamento').value,
      horario: document.getElementById('horario').value,
      observacoes: document.getElementById('observacoes').value.trim()
    };

    if (!novoAgendamento.nome_cliente || !novoAgendamento.telefone || !novoAgendamento.veiculo) {
      alert('Preencha nome, telefone e veículo. Os campos não podem conter apenas espaços.');
      return;
    }

    const botao = formulario.querySelector('button[type="submit"]');
    enviando = true;
    botao.disabled = true;
    botao.textContent = 'Salvando...';

    try {
      const resposta = await fetch('api/agendamentos', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(novoAgendamento)
      });
      const resultado = await resposta.json();
      if (!resposta.ok) {
        alert(resultado.erro || 'Não foi possível salvar o agendamento.');
        return;
      }
      if (resposta.status !== 201 || !Number.isInteger(resultado.id_agendamento)) {
        throw new Error('Resposta inesperada do servidor.');
      }

      alert('Agendamento realizado com sucesso!');
      window.location.href = 'lista.html';
    } catch (erro) {
      alert('Não foi possível confirmar o agendamento. Verifique a conexão e consulte a lista antes de tentar novamente.');
    } finally {
      enviando = false;
      botao.disabled = false;
      botao.textContent = 'Confirmar Agendamento';
    }
  });

}

document.addEventListener('DOMContentLoaded', async function () {
  const tabela = document.getElementById('tabelaAgendamentos');
  if (!tabela) return;

  function mostrarMensagem(texto) {
    tabela.textContent = '';
    const tr = document.createElement('tr');
    const td = document.createElement('td');
    td.colSpan = 7;
    td.textContent = texto;
    tr.appendChild(td);
    tabela.appendChild(tr);
  }

  mostrarMensagem('Carregando agendamentos...');

  try {
    const resposta = await fetch('api/agendamentos', { cache: 'no-store' });
    const resultado = await resposta.json();
    if (!resposta.ok) {
      mostrarMensagem(resultado.erro || 'Não foi possível consultar os agendamentos.');
      return;
    }
    if (!Array.isArray(resultado.agendamentos)) {
      throw new Error('Resposta inesperada do servidor.');
    }

    if (resultado.agendamentos.length === 0) {
      mostrarMensagem('Nenhum agendamento encontrado.');
      return;
    }

    tabela.textContent = '';
    resultado.agendamentos.forEach(item => {
      const tr = document.createElement('tr');
      const dataFormatada = item.data_agendamento.split('-').reverse().join('/');
      const colunas = [
        item.id_agendamento,
        item.nome_cliente,
        item.telefone,
        `${item.veiculo} (${item.placa})`,
        item.servico,
        `${dataFormatada} às ${item.horario.slice(0, 5)}`,
        item.observacoes || '-'
      ];

      colunas.forEach(valor => {
        const td = document.createElement('td');
        td.textContent = valor;
        tr.appendChild(td);
      });
      tabela.appendChild(tr);
    });
  } catch (erro) {
    mostrarMensagem('Não foi possível carregar os agendamentos. Verifique a conexão e atualize a página.');
  }
});
