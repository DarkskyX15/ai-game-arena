<template>
  <div ref="editorRef" class="code-mirror-editor"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, shallowRef, computed } from 'vue';
import { EditorView, basicSetup } from 'codemirror';
import { json } from '@codemirror/lang-json';
import { oneDark } from '@codemirror/theme-one-dark';
import { EditorState } from '@codemirror/state';
import { keymap } from '@codemirror/view';
import { useThemeStore } from '@/stores/theme';

const props = defineProps<{
  modelValue: string;
  language?: 'json' | 'javascript' | 'typescript';
  readonly?: boolean;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void;
}>();

const editorRef = ref<HTMLElement>();
const editorView = shallowRef<EditorView>();
const themeStore = useThemeStore();

// 当前主题
const currentTheme = computed(() => {
  return themeStore.isDarkMode ? oneDark : [];
});

// 获取语言扩展
function getLanguageExtension() {
  switch (props.language) {
    case 'json':
      return json();
    default:
      return json();
  }
}

// 创建编辑器状态
function createState(content: string) {
  return EditorState.create({
    doc: content,
    extensions: [
      basicSetup,
      getLanguageExtension(),
      currentTheme.value,
      keymap.of([
        {
          key: 'Tab',
          run: (view) => {
            view.dispatch(view.state.replaceSelection('  '));
            return true;
          },
        },
      ]),
      EditorView.updateListener.of((update) => {
        if (update.docChanged) {
          emit('update:modelValue', update.state.doc.toString());
        }
      }),
      EditorState.readOnly.of(props.readonly ?? false),
    ],
  });
}

onMounted(() => {
  if (!editorRef.value) return;

  editorView.value = new EditorView({
    state: createState(props.modelValue),
    parent: editorRef.value,
  });
});

onUnmounted(() => {
  editorView.value?.destroy();
});

// 监听外部值变化
watch(() => props.modelValue, (newValue) => {
  const view = editorView.value;
  if (!view) return;

  const currentValue = view.state.doc.toString();
  if (newValue !== currentValue) {
    view.dispatch({
      changes: { from: 0, to: currentValue.length, insert: newValue },
    });
  }
});

// 监听主题变化
watch(() => themeStore.isDarkMode, () => {
  const view = editorView.value;
  if (!view) return;

  // 重新创建状态以应用新主题
  const newState = createState(view.state.doc.toString());
  view.setState(newState);
});
</script>

<style scoped>
.code-mirror-editor {
  width: 100%;
  height: 100%;
  overflow: hidden;
}

.code-mirror-editor :deep(.cm-editor) {
  height: 100%;
  background-color: var(--color-bg-panel);
}

.code-mirror-editor :deep(.cm-scroller) {
  overflow: auto;
}
</style>
