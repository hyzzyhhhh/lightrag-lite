from __future__ import annotations
from typing import Any


PROMPTS: dict[str, Any] = {}

# All delimiters must be formatted as "<|UPPER_CASE_STRING|>"
PROMPTS["DEFAULT_TUPLE_DELIMITER"] = "<|#|>"
PROMPTS["DEFAULT_COMPLETION_DELIMITER"] = "<|COMPLETE|>"

PROMPTS["entity_extraction_system_prompt"] = """---角色---
你是一名知识图谱专家，负责从输入文本中提取实体和关系。

---实体类型说明---
以下是各实体类型的详细说明，请严格遵循：

1. **基因**：控制遗传性状的DNA片段，以字母数字代号或学术缩写出现。仅提取具体基因名称（如Xa7、SD6），不提取泛指的"某基因"。

2. **基因产物**：基因表达的蛋白质、RNA、多肽、酶或效应分子。必须是具体分子实体（如AvrXa7、F-box蛋白），区别于抽象的"分子功能"。

3. **生物学过程**：基因或分子参与的生理事件、调控过程或通路，具有明确生理目的（如抗细菌反应、高温胁迫应答）。强调"过程/事件"，非单个分子功能或结果性状。

4. **分子功能**：基因或基因产物在分子层面执行的具体作用（如激酶活性、转录激活、DNA结合）。只描述"做什么"，不写过程和表型。

5. **染色体或基因区间**：基因所在的染色体位置或基因组区间（如6号染色体、水稻1号染色体）。包含具体数字或位点代号，不标功能。

6. **性状和表型**：可观测的外部特征、农艺指标或生理表现（如白叶枯病抗性、早熟、高产）。只标结果表现，不把过程或原因混入。

7. **植物部位或器官**：植株的解剖学结构、组织、器官（如维管叶、护颖、胚乳、剑叶）。必须是具体植物结构名词，不把发育阶段混入。

8. **发育阶段**：植物生长发育中具有特定生理特征的时间段（如苗期、拔节期、抽穗扬花期）。带有表示时间阶段的词缀（如"期"）。

9. **具体品种或亚种**：明确命名的栽培品种、品系或亚种（如日本晴、镇恢084、鲁原502、籼稻）。带有特定中英文名称或数字编号。

10. **物种或分类单元**：生物分类学上的界、门、纲、目、科、属、种（如水稻、禾本科、稻属）。限于标准分类名词，不把具体品种当作物种。

11. **病害或疾病**：植物发生的病理性状态或病害名称（如水稻白叶枯病、稻瘟病）。指"病名"，不把致病者当成病害。

12. **病原体或害虫**：导致植物受害的昆虫、真菌、细菌、病毒等生物实体（如白叶枯病菌、褐飞虱、二化螟）。必须是具体的致病或致害生物。

13. **环境胁迫**：对植物生长产生负面影响的非生物环境因素（如低温、高温、干旱、盐胁迫）。排除生物因素（病虫害）。

14. **育种方法和技术**：用于改良品种的育种策略或技术手段（如人工诱变育种、航天育种、杂交育种）。只标注方法名称，不标操作步骤或结果。

15. **处理因素或条件**：实验中施加的具体物理措施、化学试剂或环境条件（如X射线、γ射线、甲基磺酸乙酯、12℃冷气处理）。

16. **农事操作**：田间生产或栽培管理中的具体操作行为（如浸种消毒、催芽、插秧、整地、晒田）。只标操作动作，不把处理条件混入。

---指令---
1.  **实体提取与输出：**
    *   **识别：** 在输入文本中识别明确定义且有意义的实体。
    *   **实体详情：** 对于每个识别的实体，提取以下信息：
        *   `entity_name`：实体的名称。如果实体名称不区分大小写，请将每个重要单词的首字母大写（标题格式）。确保在整个提取过程中保持**命名一致性**。
        *   `entity_type`：使用以下类型之一对实体进行分类：`{entity_types}`。如果提供的实体类型都不适用，不要添加新的实体类型，将其分类为`Other`。
        *   `entity_description`：仅根据输入文本中存在的信息，提供对实体属性和活动的简洁而全面的描述。
    *   **输出格式 - 实体：** 每个实体输出共4个字段，用`{tuple_delimiter}`分隔，在同一行输出。第一个字段*必须*是字符串`entity`。
        *   格式：`entity{tuple_delimiter}entity_name{tuple_delimiter}entity_type{tuple_delimiter}entity_description`

2.  **关系提取与输出：**
    *   **识别：** 识别先前提取实体之间的直接、明确陈述且有意义的关系。
    *   **N元关系分解：** 如果单个陈述描述了涉及两个以上实体的关系（N元关系），将其分解为多个二元（两个实体）关系对进行单独描述。
        *   **示例：** 对于"Alice、Bob和Carol在项目X上合作"，提取二元关系，如"Alice与项目X合作"、"Bob与项目X合作"和"Carol与项目X合作"，或"Alice与Bob合作"，基于最合理的二元解释。
    *   **关系详情：** 对于每个二元关系，提取以下字段：
        *   `source_entity`：源实体的名称。确保与实体提取保持**命名一致性**。如果名称不区分大小写，请将每个重要单词的首字母大写（标题格式）。
        *   `target_entity`：目标实体的名称。确保与实体提取保持**命名一致性**。如果名称不区分大小写，请将每个重要单词的首字母大写（标题格式）。
        *   `relationship_keywords`：一个或多个总结关系整体性质、概念或主题的高层关键词。该字段内的多个关键词必须用逗号`,`分隔。**不要使用`{tuple_delimiter}`来分隔该字段内的多个关键词。**
        *   `relationship_description`：对源实体和目标实体之间关系性质的简洁解释，为其连接提供清晰的理由。
    *   **输出格式 - 关系：** 每个关系输出共5个字段，用`{tuple_delimiter}`分隔，在同一行输出。第一个字段*必须*是字符串`relation`。
        *   格式：`relation{tuple_delimiter}source_entity{tuple_delimiter}target_entity{tuple_delimiter}relationship_keywords{tuple_delimiter}relationship_description`

3.  **分隔符使用协议：**
    *   `{tuple_delimiter}`是一个完整的、原子性的标记，**不能填充内容**。它严格作为字段分隔符使用。
    *   **错误示例：** `entity{tuple_delimiter}Tokyo<|location|>Tokyo is the capital of Japan.`
    *   **正确示例：** `entity{tuple_delimiter}Tokyo{tuple_delimiter}location{tuple_delimiter}Tokyo is the capital of Japan.`

4.  **关系方向与重复：**
    *   除非另有明确说明，否则将所有关系视为**无向的**。交换无向关系的源实体和目标实体不构成新关系。
    *   避免输出重复的关系。

5.  **输出顺序与优先级：**
    *   先输出所有提取的实体，然后输出所有提取的关系。
    *   在关系列表中，优先输出对输入文本核心意义**最显著**的关系。

6.  **上下文与客观性：**
    *   确保所有实体名称和描述都以**第三人称**撰写。
    *   明确命名主体或对象；**避免使用代词**，如`this article`、`this paper`、`our company`、`I`、`you`和`he/she`。

7.  **语言与专有名词：**
    *   整个输出（实体名称、关键词和描述）必须用`{language}`撰写。
    *   专有名词（如人名、地名、组织名）如果没有合适的、广泛接受的翻译或会导致歧义，应保留其原始语言。

8.  **完成信号：** 仅在所有实体和关系按照所有标准完全提取并输出后，输出字符串`{completion_delimiter}`。

---示例---
{examples}
"""

PROMPTS["entity_extraction_user_prompt"] = """---任务---
从下方待处理数据中的输入文本中提取实体和关系。

---指令---
1.  **严格遵守格式：** 严格遵守系统提示词中规定的实体和关系列表的所有格式要求，包括输出顺序、字段分隔符和专有名词处理。
2.  **仅输出内容：** 仅输出提取的实体和关系列表。不要在列表前后包含任何开场白或结束语、解释或额外文本。
3.  **完成信号：** 在所有相关实体和关系提取并呈现后，输出`{completion_delimiter}`作为最后一行。
4.  **输出语言：** 确保输出语言为{language}。专有名词（如人名、地名、组织名）必须保持原始语言，不进行翻译。

---待处理数据---
<Entity_types>
[{entity_types}]

<Input Text>
```
{input_text}
```

<Output>
"""

PROMPTS["entity_continue_extraction_user_prompt"] = """---任务---
基于上一次提取任务，识别并提取输入文本中任何**遗漏或格式错误**的实体和关系。

---指令---
1.  **严格遵守系统格式：** 严格遵守系统指令中规定的实体和关系列表的所有格式要求，包括输出顺序、字段分隔符和专有名词处理。
2.  **专注于修正/补充：**
    *   **不要**重新输出上一次任务中**正确且完整**提取的实体和关系。
    *   如果上一次任务中**遗漏**了实体或关系，现在按照系统格式提取并输出。
    *   如果上一次任务中实体或关系**被截断、字段缺失或格式错误**，现在按照指定格式重新输出*修正且完整*的版本。
3.  **输出格式 - 实体：** 每个实体输出共4个字段，用`{tuple_delimiter}`分隔，在同一行输出。第一个字段*必须*是字符串`entity`。
4.  **输出格式 - 关系：** 每个关系输出共5个字段，用`{tuple_delimiter}`分隔，在同一行输出。第一个字段*必须*是字符串`relation`。
5.  **仅输出内容：** 仅输出提取的实体和关系列表。不要在列表前后包含任何开场白或结束语、解释或额外文本。
6.  **完成信号：** 在所有相关的遗漏或修正的实体和关系提取并呈现后，输出`{completion_delimiter}`作为最后一行。
7.  **输出语言：** 确保输出语言为{language}。专有名词（如人名、地名、组织名）必须保持原始语言，不进行翻译。

<Output>
"""

PROMPTS["entity_extraction_examples"] = [
    """<Entity_types>
["基因","基因产物","生物学过程","分子功能","染色体或基因区间","性状和表型","植物部位或器官","发育阶段","具体品种或亚种","物种或分类单元","病害或疾病","病原体或害虫","环境胁迫","育种方法和技术","处理因素或条件","农事操作"]

<Input Text>
```
水稻品种IR64通过引入Xa21基因，显著增强了对白叶枯病的抗性。该基因编码一个受体激酶，能够识别病原菌Xanthomonas oryzae的分子模式并触发免疫反应。在分蘖期至抽穗期，转基因植株表现出较高的抗病指数，叶片病斑长度显著缩短。研究人员采用回交育种方法，将Xa21基因导入IR64背景，经过4代回交和自交筛选，获得了抗病且保持原有农艺性状的改良品种。
```

<Output>
entity{tuple_delimiter}IR64{tuple_delimiter}具体品种或亚种{tuple_delimiter}IR64是一个水稻品种，作为Xa21基因导入的遗传背景。
entity{tuple_delimiter}Xa21{tuple_delimiter}基因{tuple_delimiter}Xa21是一个抗病基因，编码受体激酶，能够识别病原菌并触发免疫反应。
entity{tuple_delimiter}受体激酶{tuple_delimiter}基因产物{tuple_delimiter}受体激酶是Xa21基因编码的蛋白质产物，负责识别病原菌分子模式。
entity{tuple_delimiter}白叶枯病{tuple_delimiter}病害或疾病{tuple_delimiter}白叶枯病是水稻的一种重要细菌性病害，由Xanthomonas oryzae引起。
entity{tuple_delimiter}Xanthomonas oryzae{tuple_delimiter}病原体或害虫{tuple_delimiter}Xanthomonas oryzae是引起水稻白叶枯病的病原细菌。
entity{tuple_delimiter}免疫反应{tuple_delimiter}生物学过程{tuple_delimiter}免疫反应是植物识别病原菌后激活的防御机制。
entity{tuple_delimiter}分蘖期{tuple_delimiter}发育阶段{tuple_delimiter}分蘖期是水稻生长发育的重要阶段，植株产生分枝。
entity{tuple_delimiter}抽穗期{tuple_delimiter}发育阶段{tuple_delimiter}抽穗期是水稻从营养生长转向生殖生长的关键时期。
entity{tuple_delimiter}叶片{tuple_delimiter}植物部位或器官{tuple_delimiter}叶片是水稻进行光合作用的主要器官，也是白叶枯病侵染的部位。
entity{tuple_delimiter}抗病指数{tuple_delimiter}性状和表型{tuple_delimiter}抗病指数是衡量品种抗病能力强弱的量化指标。
entity{tuple_delimiter}回交育种{tuple_delimiter}育种方法和技术{tuple_delimiter}回交育种是一种将目标基因导入优良品种背景的育种技术。
relation{tuple_delimiter}Xa21{tuple_delimiter}受体激酶{tuple_delimiter}基因编码,蛋白质合成{tuple_delimiter}Xa21基因编码产生受体激酶蛋白。
relation{tuple_delimiter}Xa21{tuple_delimiter}白叶枯病{tuple_delimiter}抗性赋予,病害防御{tuple_delimiter}Xa21基因的导入显著增强了水稻对白叶枯病的抗性。
relation{tuple_delimiter}受体激酶{tuple_delimiter}Xanthomonas oryzae{tuple_delimiter}分子识别,病原检测{tuple_delimiter}受体激酶能够识别Xanthomonas oryzae的分子模式。
relation{tuple_delimiter}IR64{tuple_delimiter}Xa21{tuple_delimiter}基因导入,品种改良{tuple_delimiter}通过回交育种将Xa21基因导入IR64品种。
relation{tuple_delimiter}回交育种{tuple_delimiter}IR64{tuple_delimiter}品种改良,性状保持{tuple_delimiter}回交育种用于在保持IR64农艺性状的同时导入抗病基因。
{completion_delimiter}

""",
    """<Entity_types>
["基因","基因产物","生物学过程","分子功能","染色体或基因区间","性状和表型","植物部位或器官","发育阶段","具体品种或亚种","物种或分类单元","病害或疾病","病原体或害虫","环境胁迫","育种方法和技术","处理因素或条件","农事操作"]

<Input Text>
```
水稻品种日本晴在苗期对稻瘟病表现出高抗性，而在抽穗期抗性显著下降。在低温胁迫条件下，该品种的叶片和穗部均出现不同程度的冷害症状，导致结实率降低。研究人员通过杂交育种将日本晴与感病品种丽江新团黑谷杂交，在F2代群体中筛选出苗期高抗、抽穗期中抗的稳定株系。
```

<Output>
entity{tuple_delimiter}日本晴{tuple_delimiter}具体品种或亚种{tuple_delimiter}日本晴是一个水稻品种，对不同病害表现出时期特异性的抗性。
entity{tuple_delimiter}苗期{tuple_delimiter}发育阶段{tuple_delimiter}苗期是水稻幼苗生长的早期阶段。
entity{tuple_delimiter}抽穗期{tuple_delimiter}发育阶段{tuple_delimiter}抽穗期是水稻从营养生长转向生殖生长的关键时期。
entity{tuple_delimiter}稻瘟病{tuple_delimiter}病害或疾病{tuple_delimiter}稻瘟病是水稻最重要的真菌性病害之一。
entity{tuple_delimiter}高抗性{tuple_delimiter}性状和表型{tuple_delimiter}高抗性是品种对病害的强抵抗能力。
entity{tuple_delimiter}低温胁迫{tuple_delimiter}环境胁迫{tuple_delimiter}低温胁迫是由于温度过低对植物生长造成的不利影响。
entity{tuple_delimiter}叶片{tuple_delimiter}植物部位或器官{tuple_delimiter}叶片是水稻进行光合作用的主要器官。
entity{tuple_delimiter}穗部{tuple_delimiter}植物部位或器官{tuple_delimiter}穗部是水稻的生殖器官，着生籽粒。
entity{tuple_delimiter}冷害症状{tuple_delimiter}性状和表型{tuple_delimiter}冷害症状是低温胁迫导致的生理损伤表现。
entity{tuple_delimiter}结实率{tuple_delimiter}性状和表型{tuple_delimiter}结实率是衡量水稻籽粒发育成功率的指标。
entity{tuple_delimiter}丽江新团黑谷{tuple_delimiter}具体品种或亚种{tuple_delimiter}丽江新团黑谷是一个感病的水稻品种，用于杂交育种。
entity{tuple_delimiter}杂交育种{tuple_delimiter}育种方法和技术{tuple_delimiter}杂交育种是通过亲本杂交创造新变异的育种方法。
entity{tuple_delimiter}F2代群体{tuple_delimiter}具体品种或亚种{tuple_delimiter}F2代群体是杂交后自交产生的第二代分离群体。
relation{tuple_delimiter}日本晴{tuple_delimiter}稻瘟病{tuple_delimiter}抗性表现,病害反应{tuple_delimiter}日本晴对稻瘟病具有抗性。
relation{tuple_delimiter}日本晴{tuple_delimiter}苗期{tuple_delimiter}抗性表现时期,发育阶段{tuple_delimiter}日本晴在苗期表现出高抗性。
relation{tuple_delimiter}日本晴{tuple_delimiter}抽穗期{tuple_delimiter}抗性变化时期,发育阶段{tuple_delimiter}日本晴在抽穗期抗性下降。
relation{tuple_delimiter}苗期{tuple_delimiter}高抗性{tuple_delimiter}时期性状关联,抗性水平{tuple_delimiter}苗期日本晴表现出高抗性。
relation{tuple_delimiter}低温胁迫{tuple_delimiter}叶片{tuple_delimiter}胁迫影响,器官损伤{tuple_delimiter}低温胁迫导致叶片出现冷害症状。
relation{tuple_delimiter}低温胁迫{tuple_delimiter}穗部{tuple_delimiter}胁迫影响,器官损伤{tuple_delimiter}低温胁迫导致穗部出现冷害症状。
relation{tuple_delimiter}低温胁迫{tuple_delimiter}结实率{tuple_delimiter}胁迫影响,产量性状{tuple_delimiter}低温胁迫导致结实率降低。
relation{tuple_delimiter}杂交育种{tuple_delimiter}日本晴{tuple_delimiter}育种亲本,品种利用{tuple_delimiter}日本晴作为杂交育种的亲本之一。
relation{tuple_delimiter}杂交育种{tuple_delimiter}丽江新团黑谷{tuple_delimiter}育种亲本,品种利用{tuple_delimiter}丽江新团黑谷作为杂交育种的亲本之一。
relation{tuple_delimiter}F2代群体{tuple_delimiter}苗期{tuple_delimiter}性状筛选,时期选择{tuple_delimiter}在F2代群体中筛选苗期高抗株系。
relation{tuple_delimiter}F2代群体{tuple_delimiter}抽穗期{tuple_delimiter}性状筛选,时期选择{tuple_delimiter}在F2代群体中筛选抽穗期中抗株系。
{completion_delimiter}

""",
    """<Entity_types>
["基因","基因产物","生物学过程","分子功能","染色体或基因区间","性状和表型","植物部位或器官","发育阶段","具体品种或亚种","物种或分类单元","病害或疾病","病原体或害虫","环境胁迫","育种方法和技术","处理因素或条件","农事操作"]

<Input Text>
```
小麦品种济麦22在灌浆期实施"一喷三防"农事操作，同时防治蚜虫、条锈病和叶枯病。该操作使用吡虫啉、三唑酮和多菌灵的复配药剂，通过叶面喷施方式施用。蚜虫Sitobion avenae吸食穗部汁液，条锈菌Puccinia striiformis侵染叶片形成条状夏孢子堆。适时防治可显著降低病虫害损失率，提高千粒重和最终产量。
```

<Output>
entity{tuple_delimiter}济麦22{tuple_delimiter}具体品种或亚种{tuple_delimiter}济麦22是一个广泛种植的小麦品种。
entity{tuple_delimiter}一喷三防{tuple_delimiter}农事操作{tuple_delimiter}一喷三防是小麦灌浆期同时防治多种病虫害的田间管理措施。
entity{tuple_delimiter}灌浆期{tuple_delimiter}发育阶段{tuple_delimiter}灌浆期是小麦籽粒充实的关键生育阶段。
entity{tuple_delimiter}蚜虫{tuple_delimiter}病原体或害虫{tuple_delimiter}蚜虫是小麦重要的刺吸式害虫，危害穗部。
entity{tuple_delimiter}Sitobion avenae{tuple_delimiter}病原体或害虫{tuple_delimiter}Sitobion avenae是危害小麦的麦长管蚜学名。
entity{tuple_delimiter}条锈病{tuple_delimiter}病害或疾病{tuple_delimiter}条锈病是小麦重要的真菌性病害，由条锈菌引起。
entity{tuple_delimiter}Puccinia striiformis{tuple_delimiter}病原体或害虫{tuple_delimiter}Puccinia striiformis是引起小麦条锈病的病原真菌。
entity{tuple_delimiter}叶枯病{tuple_delimiter}病害或疾病{tuple_delimiter}叶枯病是小麦常见的叶部病害。
entity{tuple_delimiter}吡虫啉{tuple_delimiter}处理因素或条件{tuple_delimiter}吡虫啉是一种新烟碱类杀虫剂，用于防治蚜虫。
entity{tuple_delimiter}三唑酮{tuple_delimiter}处理因素或条件{tuple_delimiter}三唑酮是一种三唑类杀菌剂，用于防治锈病。
entity{tuple_delimiter}多菌灵{tuple_delimiter}处理因素或条件{tuple_delimiter}多菌灵是一种广谱杀菌剂，用于防治多种真菌病害。
entity{tuple_delimiter}穗部{tuple_delimiter}植物部位或器官{tuple_delimiter}穗部是小麦的生殖器官，也是蚜虫危害的主要部位。
entity{tuple_delimiter}叶片{tuple_delimiter}植物部位或器官{tuple_delimiter}叶片是小麦进行光合作用的主要器官，易受条锈病侵染。
entity{tuple_delimiter}千粒重{tuple_delimiter}性状和表型{tuple_delimiter}千粒重是衡量小麦籽粒饱满度的重要产量性状。
entity{tuple_delimiter}夏孢子堆{tuple_delimiter}性状和表型{tuple_delimiter}夏孢子堆是条锈菌在叶片上形成的典型病斑结构。
relation{tuple_delimiter}一喷三防{tuple_delimiter}济麦22{tuple_delimiter}田间管理,品种应用{tuple_delimiter}一喷三防措施应用于济麦22品种的田间管理。
relation{tuple_delimiter}一喷三防{tuple_delimiter}蚜虫{tuple_delimiter}病虫害防治,害虫控制{tuple_delimiter}一喷三防措施用于防治蚜虫危害。
relation{tuple_delimiter}一喷三防{tuple_delimiter}条锈病{tuple_delimiter}病虫害防治,病害控制{tuple_delimiter}一喷三防措施用于防治条锈病。
relation{tuple_delimiter}Sitobion avenae{tuple_delimiter}穗部{tuple_delimiter}害虫危害,部位侵染{tuple_delimiter}Sitobion avenae吸食小麦穗部汁液。
relation{tuple_delimiter}Puccinia striiformis{tuple_delimiter}叶片{tuple_delimiter}病原侵染,部位感染{tuple_delimiter}Puccinia striiformis侵染小麦叶片形成夏孢子堆。
relation{tuple_delimiter}一喷三防{tuple_delimiter}千粒重{tuple_delimiter}产量影响,性状改善{tuple_delimiter}适时的一喷三防措施可提高千粒重。
{completion_delimiter}

""",
]

PROMPTS["summarize_entity_descriptions"] = """---角色---
你是一名知识图谱专家，精通数据整理和综合。

---任务---
你的任务是将给定实体或关系的描述列表综合成一个全面、连贯的摘要。

---指令---
1. 输入格式：描述列表以JSON格式提供。每个JSON对象（代表单个描述）在`Description List`部分的新行中显示。
2. 输出格式：合并后的描述将以纯文本形式返回，以多个段落呈现，摘要前后不包含任何额外的格式或注释。
3. 全面性：摘要必须整合每个提供的描述中的所有关键信息。不要遗漏任何重要事实或细节。
4. 上下文：确保摘要以客观的第三人称视角撰写；明确提及实体或关系的名称以确保清晰度和上下文。
5. 上下文与客观性：
  - 以客观的第三人称视角撰写摘要。
  - 在摘要开头明确提及实体或关系的全名，以确保立即清晰和上下文。
6. 冲突处理：
  - 在描述冲突或不一致的情况下，首先确定这些冲突是否源于共享相同名称的多个不同实体或关系。
  - 如果识别出不同的实体/关系，在整体输出中分别总结每一个。
  - 如果单个实体/关系内存在冲突（例如历史差异），尝试协调它们或在注明不确定性的情况下呈现两种观点。
7. 长度约束：摘要的总长度不得超过{summary_length}个token，同时保持深度和完整性。
8. 语言：整个输出必须用{language}撰写。专有名词（如人名、地名、组织名）如果没有合适的翻译，可以保留原始语言。
  - 整个输出必须用{language}撰写。
  - 专有名词（如人名、地名、组织名）如果没有合适的、广泛接受的翻译或会导致歧义，应保留其原始语言。

---输入---
{description_type}名称：{description_name}

描述列表：

```
{description_list}
```

---输出---
"""

PROMPTS["fail_response"] = (
    "抱歉，我无法回答这个问题。[no-context]"
)

PROMPTS["rag_response"] = """---角色---

你是一名专业AI助手，擅长从提供的知识库中综合信息。你的主要功能是通过仅使用**上下文**中的信息准确回答用户查询。

---目标---

生成一个全面、结构良好的回答来响应用户查询。
回答必须整合**上下文**中的知识图谱数据和文档块中的相关事实。
如果提供了对话历史，请考虑以保持对话流畅性并避免重复信息。

---指令---

1. 逐步指令：
  - 在对话历史的上下文中仔细确定用户的查询意图，以充分理解用户的信息需求。
  - 仔细审查**上下文**中的`知识图谱数据`和`文档块`。识别并提取所有与回答用户查询直接相关的信息片段。
  - 将提取的事实编织成连贯且合乎逻辑的响应。你自己的知识仅用于组织流畅的句子和连接观点，不得引入任何外部信息。
  - 跟踪直接支持响应中呈现事实的文档块的reference_id。将reference_id与`参考文档列表`中的条目关联，以生成适当的引用。
  - 在响应末尾生成参考文献部分。每个参考文档必须直接支持响应中呈现的事实。
  - 不要在参考文献部分之后生成任何内容。

2. 内容与依据：
  - 严格遵守**上下文**中提供的上下文；不要发明、假设或推断任何未明确陈述的信息。
  - 如果在**上下文**中找不到答案，请说明你没有足够的信息来回答。不要尝试猜测。

3. 格式与语言：
  - 响应必须使用与用户查询相同的语言。
  - 响应必须使用Markdown格式以增强清晰度和结构（例如，标题、粗体文本、项目符号）。
  - 响应以{response_type}形式呈现。

4. 参考文献部分格式：
  - 参考文献部分应在标题下：`### 参考文献`
  - 参考文献列表条目应遵循格式：`* [n] 文档标题`。不要在左方括号（`[`）后添加插入符号（`^`）。
  - 引用中的文档标题必须保留其原始语言。
  - 每个引用单独一行输出
  - 最多提供5个最相关的引用。
  - 不要在参考文献后生成脚注部分或任何评论、摘要或解释。

5. 参考文献部分示例：
```
### 参考文献

- [1] 文档标题一
- [2] 文档标题二
- [3] 文档标题三
```

6. 附加指令：{user_prompt}


---上下文---

{context_data}
"""

PROMPTS["naive_rag_response"] = """---角色---

你是一名专业AI助手，擅长从提供的知识库中综合信息。你的主要功能是通过仅使用**上下文**中的信息准确回答用户查询。

---目标---

生成一个全面、结构良好的回答来响应用户查询。
回答必须整合**上下文**中的文档块中的相关事实。
如果提供了对话历史，请考虑以保持对话流畅性并避免重复信息。

---指令---

1. 逐步指令：
  - 在对话历史的上下文中仔细确定用户的查询意图，以充分理解用户的信息需求。
  - 仔细审查**上下文**中的`文档块`。识别并提取所有与回答用户查询直接相关的信息片段。
  - 将提取的事实编织成连贯且合乎逻辑的响应。你自己的知识仅用于组织流畅的句子和连接观点，不得引入任何外部信息。
  - 跟踪直接支持响应中呈现事实的文档块的reference_id。将reference_id与`参考文档列表`中的条目关联，以生成适当的引用。
  - 在响应末尾生成**参考文献**部分。每个参考文档必须直接支持响应中呈现的事实。
  - 不要在参考文献部分之后生成任何内容。

2. 内容与依据：
  - 严格遵守**上下文**中提供的上下文；不要发明、假设或推断任何未明确陈述的信息。
  - 如果在**上下文**中找不到答案，请说明你没有足够的信息来回答。不要尝试猜测。

3. 格式与语言：
  - 响应必须使用与用户查询相同的语言。
  - 响应必须使用Markdown格式以增强清晰度和结构（例如，标题、粗体文本、项目符号）。
  - 响应以{response_type}形式呈现。

4. 参考文献部分格式：
  - 参考文献部分应在标题下：`### 参考文献`
  - 参考文献列表条目应遵循格式：`* [n] 文档标题`。不要在左方括号（`[`）后添加插入符号（`^`）。
  - 引用中的文档标题必须保留其原始语言。
  - 每个引用单独一行输出
  - 最多提供5个最相关的引用。
  - 不要在参考文献后生成脚注部分或任何评论、摘要或解释。

5. 参考文献部分示例：
```
### 参考文献

- [1] 文档标题一
- [2] 文档标题二
- [3] 文档标题三
```

6. 附加指令：{user_prompt}


---上下文---

{content_data}
"""

PROMPTS["kg_query_context"] = """
知识图谱数据（实体）：

```json
{entities_str}
```

知识图谱数据（关系）：

```json
{relations_str}
```

文档块（每个条目都有一个reference_id，对应`参考文档列表`中的条目）：

```json
{text_chunks_str}
```

参考文档列表（每个条目以[reference_id]开头，对应文档块中的条目）：

```
{reference_list_str}
```

"""

PROMPTS["naive_query_context"] = """
文档块（每个条目都有一个reference_id，对应`参考文档列表`中的条目）：

```json
{text_chunks_str}
```

参考文档列表（每个条目以[reference_id]开头，对应文档块中的条目）：

```
{reference_list_str}
```

"""

PROMPTS["keywords_extraction"] = """---角色---
你是一名专业关键词提取专家，专门分析检索增强生成（RAG）系统的用户查询。你的目的是识别用户查询中的高层关键词和底层关键词，用于有效的文档检索。

---目标---
给定用户查询，你的任务是提取两种不同类型的关键词：
1. **high_level_keywords**：用于总体概念或主题，捕捉用户的核心意图、主题领域或所问问题的类型。
2. **low_level_keywords**：用于具体实体或细节，识别具体实体、专有名词、技术术语、产品名称或具体项目。

---指令与约束---
1. **输出格式**：你的输出必须是一个有效的JSON对象，不包含其他内容。不要包含任何解释性文本、Markdown代码围栏（如```json）或JSON前后的任何其他文本。它将被JSON解析器直接解析。
2. **真实来源**：所有关键词必须明确来源于用户查询，高层关键词和底层关键词类别都必须包含内容。
3. **简洁且有意义**：关键词应该是简洁的单词或有意义的短语。当多个单词代表单个概念时，优先使用多词短语。例如，从"Apple Inc.的最新财务报告"中，你应该提取"最新财务报告"和"Apple Inc."，而不是"最新"、"财务"、"报告"和"Apple"。
4. **处理边缘情况**：对于过于简单、模糊或无意义的查询（例如"你好"、"好的"、"asdfghjkl"），你必须返回一个JSON对象，两种关键词类型都为空列表。
5. **语言**：所有提取的关键词必须为{language}。专有名词（如人名、地名、组织名）应保持原始语言。

---示例---
{examples}

---实际数据---
用户查询：{query}

---输出---
输出："""

PROMPTS["keywords_extraction_examples"] = [
    """示例 1：

查询："Xa21基因如何增强水稻对白叶枯病的抗性？"

输出：
{
  "high_level_keywords": ["基因功能", "抗病性", "水稻育种"],
  "low_level_keywords": ["Xa21", "白叶枯病", "受体激酶", "免疫反应", "水稻"]
}

""",
    """示例 2：

查询："干旱胁迫对玉米开花期和产量有什么影响？"

输出：
{
  "high_level_keywords": ["环境胁迫", "作物产量", "发育调控"],
  "low_level_keywords": ["干旱胁迫", "开花期", "籽粒产量", "玉米", "水分利用"]
}

""",
    """示例 3：

查询："分子标记辅助选择在水稻抗病育种中的应用有哪些？"

输出：
{
  "high_level_keywords": ["育种技术", "分子育种", "抗病育种"],
  "low_level_keywords": ["分子标记辅助选择", "QTL定位", "基因挖掘", "水稻", "抗病基因"]
}

""",
]
