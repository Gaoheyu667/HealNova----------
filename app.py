from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
import os
import requests
import logging
from dotenv import load_dotenv
import time
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.DEBUG,  # 更改为 DEBUG 级别以查看更多信息
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 设置 requests 库的日志级别
logging.getLogger('requests').setLevel(logging.DEBUG)
logging.getLogger('urllib3').setLevel(logging.DEBUG)

load_dotenv()

app = FastAPI(
    title="医疗专家会诊系统",
    description="基于硅基流动API的多专家会诊系统",
    version="1.0.0"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应该设置具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
API_KEY = os.getenv("SILICONFLOW_API_KEY")
API_BASE_URL = os.getenv("SILICONFLOW_API_BASE_URL")

if not API_KEY or not API_BASE_URL:
    raise ValueError("Missing required environment variables: SILICONFLOW_API_KEY or SILICONFLOW_API_BASE_URL")

# Define medical experts
MEDICAL_EXPERTS = {
    "cardiologist": "心血管专家，擅长心脏疾病诊断和治疗",
    "neurologist": "神经科专家，擅长神经系统疾病诊断和治疗",
    "oncologist": "肿瘤科专家，擅长癌症诊断和治疗",
    "endocrinologist": "内分泌科专家，擅长内分泌系统疾病诊断和治疗",
    "general_practitioner": "全科医生，擅长综合诊断和基础治疗"
}

class ConsultationRequest(BaseModel):
    patient_query: str = Field(..., min_length=10, description="患者的症状描述和问题")
    selected_experts: List[str] = Field(default=list(MEDICAL_EXPERTS.keys()), description="选择的专家列表")

class ExpertAnalysis(BaseModel):
    expert: str
    analysis: str
    timestamp: str

class ConsultationResponse(BaseModel):
    expert_analyses: List[ExpertAnalysis]
    summary: str
    final_decision: str
    consultation_id: str
    timestamp: str

def call_siliconflow_api(prompt: str, expert_role: str, max_retries: int = 3) -> str:
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "Qwen/Qwen3-235B-A22B",
        "messages": [
            {"role": "system", "content": f"你是一位{expert_role}，请用专业的知识分析以下医疗问题。请使用Markdown格式输出，包括标题、列表、重点强调等。"},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 2000
    }
    
    for attempt in range(max_retries):
        try:
            logger.info(f"Making API call to {API_BASE_URL}/chat/completions")
            logger.debug(f"Request data: {data}")
            
            response = requests.post(
                f"{API_BASE_URL}/chat/completions",
                headers=headers,
                json=data,
                timeout=30  # 30秒超时
            )
            
            if response.status_code != 200:
                logger.error(f"API call failed with status code {response.status_code}")
                logger.error(f"Response: {response.text}")
                if attempt == max_retries - 1:
                    raise HTTPException(
                        status_code=500,
                        detail=f"API call failed with status code {response.status_code}: {response.text}"
                    )
                continue
                
            response_data = response.json()
            logger.debug(f"Response data: {response_data}")
            return response_data["choices"][0]["message"]["content"]
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request exception: {str(e)}")
            if attempt == max_retries - 1:
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to get response from AI model: {str(e)}"
                )
            logger.warning(f"API call attempt {attempt + 1} failed, retrying...")
            time.sleep(1)  # 等待1秒后重试
            
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            if attempt == max_retries - 1:
                raise HTTPException(
                    status_code=500,
                    detail=f"Unexpected error during API call: {str(e)}"
                )
            logger.warning(f"API call attempt {attempt + 1} failed, retrying...")
            time.sleep(1)  # 等待1秒后重试

@app.post("/consult", response_model=ConsultationResponse)
async def medical_consultation(request: ConsultationRequest, background_tasks: BackgroundTasks):
    # 验证选择的专家是否有效
    invalid_experts = [expert for expert in request.selected_experts if expert not in MEDICAL_EXPERTS]
    if invalid_experts:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid expert(s) selected: {', '.join(invalid_experts)}"
        )

    consultation_id = f"consult_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    logger.info(f"Starting consultation {consultation_id}")

    try:
        # Step 1: Expert Analysis
        expert_analyses = []
        for expert in request.selected_experts:
            expert_role = MEDICAL_EXPERTS[expert]
            logger.info(f"Getting analysis from {expert}")
            analysis = call_siliconflow_api(request.patient_query, expert_role)
            expert_analyses.append(ExpertAnalysis(
                expert=expert,
                analysis=analysis,
                timestamp=datetime.now().isoformat()
            ))
        
        # Step 2: Generate Summary
        logger.info("Generating summary")
        summary_prompt = f"""
        请根据以下专家分析，生成一份综合报告，使用Markdown格式输出：
        {[f"### {analysis.expert}\n{analysis.analysis}" for analysis in expert_analyses]}
        """
        summary = call_siliconflow_api(summary_prompt, "医疗报告撰写专家")
        
        # Step 3: Final Decision
        logger.info("Generating final decision")
        decision_prompt = f"""
        基于以下综合报告，请给出最终的治疗建议，使用Markdown格式输出：
        {summary}
        """
        final_decision = call_siliconflow_api(decision_prompt, "医疗决策专家")
        
        # 记录咨询结果
        background_tasks.add_task(
            logger.info,
            f"Consultation {consultation_id} completed successfully"
        )
        
        return ConsultationResponse(
            expert_analyses=expert_analyses,
            summary=summary,
            final_decision=final_decision,
            consultation_id=consultation_id,
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        logger.error(f"Error in consultation {consultation_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred during the consultation: {str(e)}"
        )

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 