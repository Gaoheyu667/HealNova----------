<script setup lang="ts">
import { ElConfigProvider } from 'element-plus'
import ChatInterface from './components/ChatInterface.vue'
</script>

<template>
  <el-config-provider>
    <ChatInterface />
  </el-config-provider>
</template>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  background-color: #f0f2f5;
}
</style>
