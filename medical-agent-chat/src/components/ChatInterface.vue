<template>
  <div class="chat-container">
    <div class="expert-selection">
      <h3>选择会诊专家</h3>
      <el-checkbox-group v-model="selectedExperts">
        <el-checkbox v-for="expert in experts" :key="expert.id" :label="expert.id">
          {{ expert.name }}
        </el-checkbox>
      </el-checkbox-group>
    </div>

    <div class="chat-messages" ref="messagesContainer">
      <div v-for="(message, index) in messages" :key="index" 
           :class="['message', message.type === 'user' ? 'user-message' : 'agent-message']">
        <div class="message-content">
          <div v-if="message.type === 'user'" class="user-avatar">
            <el-avatar icon="UserFilled" />
          </div>
          <div v-else class="agent-avatar">
            <el-avatar icon="Service" />
          </div>
          <div class="message-text">
            <div v-if="message.text" class="text-content" v-html="renderMarkdown(message.text)"></div>
            <div v-if="message.image" class="image-content">
              <el-image :src="message.image" fit="contain" />
            </div>
            <div v-if="message.expertAnalyses" class="expert-analyses">
              <div v-for="(analysis, idx) in message.expertAnalyses" :key="idx" class="expert-analysis">
                <h4>{{ analysis.expert }}</h4>
                <div v-html="renderMarkdown(analysis.analysis)"></div>
              </div>
            </div>
            <div v-if="message.summary" class="summary">
              <h4>综合报告</h4>
              <div v-html="renderMarkdown(message.summary)"></div>
            </div>
            <div v-if="message.finalDecision" class="final-decision">
              <h4>最终建议</h4>
              <div v-html="renderMarkdown(message.finalDecision)"></div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="input-area">
      <div class="input-container">
        <el-input
          v-model="inputText"
          type="textarea"
          :rows="3"
          placeholder="请输入您的症状描述（至少10个字符）..."
          @keyup.enter.native="sendMessage"
        />
        <div class="input-actions">
          <el-upload
            class="upload-demo"
            action="#"
            :auto-upload="false"
            :show-file-list="false"
            @change="handleImageUpload"
          >
            <el-button type="primary" :icon="Picture" circle />
          </el-upload>
          <el-button 
            type="primary" 
            @click="sendMessage" 
            :icon="Position" 
            circle 
            :loading="isLoading"
            :disabled="!inputText.trim() || selectedExperts.length === 0"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { Picture, Position } from '@element-plus/icons-vue'
import { api } from '../services/api'
import { ElMessage } from 'element-plus'
import MarkdownIt from 'markdown-it'
import type { MarkdownIt as MarkdownItType } from 'markdown-it'

const md: MarkdownItType = new MarkdownIt({
  html: true,
  linkify: true,
  typographer: true
})

interface Message {
  type: 'user' | 'agent'
  text?: string
  image?: string
  expertAnalyses?: any[]
  summary?: string
  finalDecision?: string
}

const messages = ref<Message[]>([])
const inputText = ref('')
const messagesContainer = ref<HTMLElement | null>(null)
const isLoading = ref(false)
const selectedExperts = ref<string[]>(['cardiologist', 'neurologist', 'general_practitioner'])

const experts = [
  { id: 'cardiologist', name: '心血管专家' },
  { id: 'neurologist', name: '神经科专家' },
  { id: 'oncologist', name: '肿瘤科专家' },
  { id: 'endocrinologist', name: '内分泌科专家' },
  { id: 'general_practitioner', name: '全科医生' }
]

const renderMarkdown = (text: string) => {
  return md.render(text)
}

const scrollToBottom = async () => {
  await nextTick()
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

const sendMessage = async () => {
  if (!inputText.value.trim() || selectedExperts.value.length === 0) return
  
  if (inputText.value.trim().length < 10) {
    ElMessage.warning('请输入至少10个字符的症状描述')
    return
  }
  
  const userMessage = inputText.value
  messages.value.push({
    type: 'user',
    text: userMessage
  })
  
  inputText.value = ''
  isLoading.value = true
  scrollToBottom()
  
  try {
    const response = await api.getConsultation({
      patient_query: userMessage,
      selected_experts: selectedExperts.value
    })

    messages.value.push({
      type: 'agent',
      expertAnalyses: response.expert_analyses,
      summary: response.summary,
      finalDecision: response.final_decision
    })
  } catch (error) {
    ElMessage.error('获取会诊结果失败，请稍后重试')
    console.error('Error:', error)
  } finally {
    isLoading.value = false
    scrollToBottom()
  }
}

const handleImageUpload = (file: any) => {
  const reader = new FileReader()
  reader.onload = (e) => {
    messages.value.push({
      type: 'user',
      image: e.target?.result as string
    })
    scrollToBottom()
  }
  reader.readAsDataURL(file.raw)
}

onMounted(async () => {
  try {
    const health = await api.checkHealth()
    console.log('API health check:', health)
  } catch (error) {
    ElMessage.warning('后端服务可能未启动，请确保后端服务正在运行')
  }

  // 添加欢迎消息
  messages.value.push({
    type: 'agent',
    text: '您好！我是医疗助手，请问有什么可以帮助您的？'
  })
})
</script>

<style scoped>
.chat-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  width: 1200px;
  margin: 0 auto;
  padding: 20px;
  background-color: #f0f2f5;
}

.expert-selection {
  background-color: white;
  padding: 20px;
  border-radius: 8px;
  margin-bottom: 20px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

.expert-selection h3 {
  margin-bottom: 15px;
  color: #2c3e50;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background-color: #ffffff;
  border-radius: 8px;
  margin-bottom: 20px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

.message {
  margin-bottom: 20px;
}

.message-content {
  display: flex;
  align-items: flex-start;
  gap: 15px;
}

.user-message {
  justify-content: flex-end;
}

.user-message .message-content {
  flex-direction: row-reverse;
}

.message-text {
  max-width: 70%;
  padding: 12px 18px;
  border-radius: 8px;
  background-color: white;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  font-size: 14px;
  line-height: 1.5;
}

.user-message .message-text {
  background-color: #409eff;
  color: white;
}

.image-content {
  margin-top: 10px;
}

.image-content .el-image {
  max-width: 300px;
  max-height: 300px;
  border-radius: 4px;
}

.input-area {
  padding: 20px;
  background-color: white;
  border-radius: 8px;
  box-shadow: 0 -2px 12px 0 rgba(0, 0, 0, 0.1);
}

.input-container {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.input-actions {
  display: flex;
  justify-content: flex-end;
  gap: 15px;
}

.el-avatar {
  width: 40px !important;
  height: 40px !important;
}

.expert-analyses {
  margin-top: 15px;
  border-top: 1px solid #eee;
  padding-top: 15px;
}

.expert-analysis {
  margin-bottom: 15px;
  padding: 10px;
  background-color: #f8f9fa;
  border-radius: 5px;
}

.expert-analysis h4 {
  color: #2c3e50;
  margin-bottom: 5px;
}

.summary, .final-decision {
  margin-top: 15px;
  padding: 15px;
  background-color: #e3f2fd;
  border-radius: 5px;
}

.summary h4, .final-decision h4 {
  color: #1976d2;
  margin-bottom: 10px;
}

:deep(.markdown-content) {
  line-height: 1.6;
}

:deep(.markdown-content h1),
:deep(.markdown-content h2),
:deep(.markdown-content h3),
:deep(.markdown-content h4) {
  margin-top: 1em;
  margin-bottom: 0.5em;
  color: #2c3e50;
}

:deep(.markdown-content p) {
  margin-bottom: 1em;
}

:deep(.markdown-content ul),
:deep(.markdown-content ol) {
  padding-left: 2em;
  margin-bottom: 1em;
}

:deep(.markdown-content li) {
  margin-bottom: 0.5em;
}

:deep(.markdown-content strong) {
  color: #409eff;
  font-weight: bold;
}

:deep(.markdown-content em) {
  font-style: italic;
}

:deep(.markdown-content code) {
  background-color: #f5f7fa;
  padding: 0.2em 0.4em;
  border-radius: 3px;
  font-family: monospace;
}

:deep(.markdown-content pre) {
  background-color: #f5f7fa;
  padding: 1em;
  border-radius: 5px;
  overflow-x: auto;
}

:deep(.markdown-content blockquote) {
  border-left: 4px solid #409eff;
  padding-left: 1em;
  margin-left: 0;
  color: #666;
}
</style> 