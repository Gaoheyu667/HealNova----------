import axios from 'axios'

const API_BASE_URL = '/api'

export interface ExpertAnalysis {
  expert: string
  analysis: string
  timestamp: string
}

export interface ConsultationResponse {
  expert_analyses: ExpertAnalysis[]
  summary: string
  final_decision: string
  consultation_id: string
  timestamp: string
}

export interface ConsultationRequest {
  patient_query: string
  selected_experts: string[]
}

export const api = {
  async getConsultation(request: ConsultationRequest): Promise<ConsultationResponse> {
    const response = await axios.post(`${API_BASE_URL}/consult`, request)
    return response.data
  },

  async checkHealth(): Promise<{ status: string; timestamp: string }> {
    const response = await axios.get(`${API_BASE_URL}/health`)
    return response.data
  }
} 