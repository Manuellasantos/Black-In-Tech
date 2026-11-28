import { FiDatabase, FiDownload, FiFileText, FiPackage } from "react-icons/fi";
import fontes from "../data/fontes.json";
import "./FontesDados.css";

const tamanho = (bytes: number) =>
    bytes < 1024
        ? `${bytes} B`
        : `${(bytes / 1024).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} KB`;

const extensao = (arquivo: string) => arquivo.split(".").pop()?.toUpperCase() ?? "";

const caminho = (arquivo: string) => `/dados/${arquivo}`;

const FontesDados: React.FC = () => (
    <div className="insight-card fontes-card" id="fontes-de-dados">
        <div className="fontes-topo">
            <h3 className="section-title">
                <FiDatabase className="section-icon" />
                Fontes de Dados Tratadas
            </h3>

            <a
                className="fontes-baixar-tudo"
                href={caminho(fontes.pacote.arquivo)}
                download
            >
                <FiPackage />
                Baixar tudo (.zip, {tamanho(fontes.pacote.tamanhoBytes)})
            </a>
        </div>

        <p className="fontes-descricao">
            Dados já limpos e agregados que alimentam este painel. Nenhum arquivo traz dados
            individuais de assinantes. Formato: {fontes.formato}.
        </p>

        <ul className="fontes-lista">
            {fontes.arquivos.map((item) => (
                <li key={item.arquivo} className="fontes-item">
                    <span className="fontes-icone" aria-hidden="true">
                        <FiFileText />
                    </span>

                    <div className="fontes-info">
                        <span className="fontes-titulo">
                            {item.titulo}
                            <span className={`fontes-origem origem-${item.origem.split(" ")[0].toLowerCase()}`}>
                                {item.origem}
                            </span>
                        </span>
                        <span className="fontes-texto">{item.descricao}</span>
                        <span className="fontes-meta">
                            {item.arquivo} · {extensao(item.arquivo)} · {tamanho(item.tamanhoBytes)}
                            {item.linhas !== null && ` · ${item.linhas.toLocaleString("pt-BR")} linhas`}
                        </span>
                    </div>

                    <a
                        className="fontes-botao"
                        href={caminho(item.arquivo)}
                        download
                        aria-label={`Baixar ${item.titulo}`}
                    >
                        <FiDownload />
                        <span>Baixar</span>
                    </a>
                </li>
            ))}
        </ul>
    </div>
);

export default FontesDados;
