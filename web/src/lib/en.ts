// Traducciones al inglés para la sección /en/ (investigadores de otros países).
// Títulos: src/data/en-titles.tsv (id<TAB>título). Si una serie nueva no tiene traducción, se muestra en español.
import raw from '../data/en-titles.tsv?raw';

const TITLES = new Map(raw.split('\n').filter(Boolean).map((l) => l.split('\t') as [string, string]));
export const titleEn = (id: string, es: string) => TITLES.get(id) ?? es;
export const hasTitleEn = (id: string) => TITLES.has(id);

export const TOPICS: Record<string, string> = {
  empleo: 'Labor', macro: 'Macroeconomy', regional: 'Regional economy', fiscal: 'Public finance', demografia: 'Demography',
  externo: 'External sector', educacion: 'Education', finanzas: 'Finance', precios: 'Prices', vivienda: 'Housing',
  salud: 'Health', desigualdad: 'Inequality and poverty', pensiones: 'Pensions', energia: 'Energy',
  medioambiente: 'Environment', gobernanza: 'Governance', seguridad: 'Crime and safety', empresas: 'Firms', social: 'Social',
};
export const SRC_EN: Record<string, string> = {
  INE: 'National Statistics Institute (INE)', BCCh: 'Central Bank of Chile (BCCh)', 'Banco Mundial': 'World Bank', FMI: 'IMF', CEPAL: 'ECLAC (CEPALSTAT)',
  SINIM: 'Municipal Information System (SINIM)', OCDE: 'OECD', DIPRES: 'Budget Office (DIPRES)', SP: 'Pensions Supervisor (SP)', Hacienda: 'Ministry of Finance', SERNAPESCA: 'National Fisheries Service',
  SII: 'Tax Service (SII)', CMF: 'Financial Market Commission (CMF)', Mineduc: 'Ministry of Education', 'Ministerio de Minería': 'Ministry of Mining', CNE: 'National Energy Commission', MDSF: 'Ministry of Social Development',
};
export const GEO: Record<string, string> = { pais: 'National', region: 'Regions (16)', comuna: 'Municipalities (346)' };
export const FREQ: Record<string, string> = { D: 'Daily', M: 'Monthly', Q: 'Quarterly', A: 'Annual' };

const UNITS: Record<string, string> = {
  '$ por US$ internacional': 'CLP per international $', '%': '%', '% (tasa anual media)': '% (average annual rate)', '% anual': '% per year',
  '% anual sobre UF': '% per year over UF', '% bruto': '% gross', '% de la electricidad': '% of electricity',
  '% de la fuerza de trabajo': '% of labor force', '% de la fuerza laboral': '% of labor force', '% de la fuerza laboral de 15-24': '% of labor force aged 15-24',
  '% de la fuerza laboral femenina': '% of female labor force', '% de la matrícula': '% of enrollment', '% de la población': '% of population',
  '% de la población de 15+': '% of population 15+', '% de la población de 15-19 años': '% of population aged 15-19',
  '% de la población de 20-29 años': '% of population aged 20-29', '% de la población de 25+': '% of population 25+',
  '% de la población de 25-64 años': '% of population aged 25-64', '% de la población de 5 años o más': '% of population aged 5+',
  '% de la población en edad de trabajar': '% of working-age population', '% de la superficie terrestre': '% of land area',
  '% de las colocaciones de la cartera': '% of portfolio loans', '% de las exportaciones de bienes': '% of goods exports',
  '% de las mujeres de 15+': '% of women 15+', '% de las ocupadas': '% of employed women', '% de las viviendas censadas': '% of census dwellings',
  '% de las viviendas ocupadas con moradores presentes': '% of occupied dwellings with residents present', '% de los escaños': '% of seats',
  '% de los hogares': '% of households', '% de los jóvenes': '% of youth', '% de los ocupados': '% of employed', '% de personas': '% of persons',
  '% del PIB': '% of GDP', '% del PIB potencial': '% of potential GDP', '% del VAB regional': '% of regional GVA',
  '% del consumo final de energía': '% of final energy consumption', '% del empleo total': '% of total employment',
  '% del gasto corriente en salud': '% of current health expenditure', '% del ingreso': '% of income', '% del ingreso disponible': '% of disposable income',
  '% del ingreso nacional': '% of national income', '% del territorio': '% of territory', '% del total nacional': '% of national total',
  '% del uso de energía': '% of energy use', '% variación en 12 meses': '% 12-month change', '% variación mensual': '% monthly change',
  'UF anuales': 'UF per year', 'UF por empresa': 'UF per firm', 'UF por mes': 'UF per month', 'UF por trabajador': 'UF per employee',
  'US$ PPA constantes de 2021': 'constant 2021 PPP US$', 'US$ PPA corrientes por habitante': 'current PPP US$ per capita',
  'US$ PPA corrientes por ocupado': 'current PPP US$ per worker', 'US$ PPA por habitante': 'PPP US$ per capita',
  'US$ constantes de 2018 por habitante': 'constant 2018 US$ per capita', 'US$ corrientes': 'current US$',
  'US$ corrientes por habitante': 'current US$ per capita', 'US$ por habitante': 'US$ per capita', 'años': 'years', 'años de estudio': 'years of schooling',
  'defunciones': 'deaths', 'días': 'days', 'dólares por libra': 'US$ per pound', 'empresas': 'firms', 'establecimientos': 'schools',
  'estudiantes': 'students', 'euros por dólar': 'euros per US$', 'habitantes por km²': 'inhabitants per km²', 'hijos por mujer': 'children per woman',
  'hogares': 'households', 'hombres por 100 mujeres': 'men per 100 women', 'kWh por habitante': 'kWh per capita',
  'mayores de 64 por 100 menores de 15': 'people 65+ per 100 under 15', 'meses de importaciones': 'months of imports',
  'microgramos por m3': 'micrograms per m³', 'miles de millones de US$': 'billions of US$', 'miles de millones de US$ PPA': 'billions of PPP US$',
  'miles de millones de pesos': 'billions of CLP', 'miles de millones de pesos corrientes': 'billions of current CLP',
  'miles de millones de pesos encadenados': 'billions of chained CLP', 'miles de millones de pesos encadenados (ref. 2018)': 'billions of chained CLP (ref. 2018)',
  'miles de personas': 'thousands of persons', 'miles de pesos nominales': 'thousands of nominal CLP',
  'miles de pesos nominales por habitante': 'thousands of nominal CLP per inhabitant', 'miles de toneladas de cobre fino': 'thousands of tonnes of fine copper',
  'millones de US$': 'millions of US$', 'millones de US$ PPA corrientes': 'millions of current PPP US$', 'millones de US$ corrientes': 'millions of current US$',
  'millones de dólares': 'millions of US$', 'millones de personas': 'millions of persons', 'millones de pesos corrientes': 'millions of current CLP',
  'millones de pesos de 2020': 'millions of 2020 CLP', 'millones de pesos de cada año': 'millions of CLP of each year',
  'millones de pesos de cada período': 'millions of CLP of each period', 'nacimientos': 'births', 'pensiones': 'pensions', 'personas': 'persons',
  'personas (acumulado de 5 años)': 'persons (5-year cumulative)', 'personas (miles)': 'persons (thousands)', 'personas por hogar': 'persons per household',
  'pesos chilenos por dólar': 'CLP per US$', 'pesos corrientes por mes': 'current CLP per month', 'pesos de 2020 por habitante': '2020 CLP per inhabitant',
  'pesos de 2020 por ocupado': '2020 CLP per worker', 'pesos nominales por habitante': 'nominal CLP per inhabitant', 'pesos por UF': 'CLP per UF',
  'por 1.000 habitantes': 'per 1,000 inhabitants', 'por 1.000 nacidos vivos': 'per 1,000 live births', 'por 100 habitantes': 'per 100 inhabitants',
  'por 100.000 habitantes': 'per 100,000 inhabitants', 'por 100.000 nacidos vivos': 'per 100,000 live births',
  'por cada 100 personas de 15-64 años': 'per 100 people aged 15-64', 'por millón de habitantes': 'per million inhabitants',
  'puntos porcentuales': 'percentage points', 'razón': 'ratio', 'razón (veces)': 'ratio (times)', 't CO2e por habitante': 't CO2e per capita',
  'toneladas': 'tonnes', 'toneladas de CO2 equivalente': 'tonnes of CO2 equivalent', 'toneladas de CO2e por habitante': 'tonnes of CO2e per capita',
  'trabajadores': 'employees', 'viviendas': 'dwellings', 'viviendas por 1.000 habitantes': 'dwellings per 1,000 inhabitants',
  'índice (-2,5 a +2,5)': 'index (-2.5 to +2.5)', 'índice (0-1)': 'index (0-1)', 'índice (0-100)': 'index (0-100)',
  'índice (1 = bajo a 5 = alto)': 'index (1 = low to 5 = high)',
};
export function unitEn(u: string) {
  if (UNITS[u]) return UNITS[u];
  const m = u.match(/^índice\s*\(?\s*(?:base\s*)?(\d{4})\s*=\s*100\)?$/);
  return m ? `index (${m[1]} = 100)` : u;
}
