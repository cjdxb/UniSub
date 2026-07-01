<script setup lang="ts">
import { ref } from 'vue'
import Modal from '@/components/ui/Modal.vue'
import Button from '@/components/ui/Button.vue'
import Field from '@/components/ui/Field.vue'
import TextInput from '@/components/ui/TextInput.vue'
import { t } from '@/i18n'

const props = defineProps<{ initial: string }>()
const emit = defineEmits<{ (e: 'confirm', name: string): void; (e: 'close'): void }>()
const name = ref(props.initial)
</script>

<template>
  <Modal :title="t('复制为我的规则')" :subtitle="t('复制后将进入编辑页，可立即修改。')" @close="emit('close')">
    <Field :label="t('规则名')" required>
      <TextInput v-model="name" autofocus />
    </Field>
    <template #footer>
      <Button variant="ghost" @click="emit('close')">{{ t('取消') }}</Button>
      <Button variant="primary" @click="name.trim() && emit('confirm', name.trim())">{{ t('创建副本') }}</Button>
    </template>
  </Modal>
</template>
