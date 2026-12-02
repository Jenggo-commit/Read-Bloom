import { StatusBar } from 'expo-status-bar';
import React, { useEffect, useMemo, useState } from 'react';
import * as Application from 'expo-application';
import * as DocumentPicker from 'expo-document-picker';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { Linking, Modal, Pressable, ScrollView, StyleSheet, Text, TextInput, View, ActivityIndicator } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import Pdf from 'react-native-pdf';

type Book = { title: string; author: string; category: string; description: string; progress: number; color: string; favorite?: boolean; uri?: string };
const starterBooks: Book[] = [
  { title: 'White Nights', author: 'Fyodor Dostoevsky', category: 'Classic', description: 'A tender, dreamlike story of loneliness and a few unforgettable summer nights.', progress: 0, color: '#c9bdf2' },
  { title: 'The Quiet Hours', author: 'Read Bloom Library', category: 'Literary', description: 'A calm place for stories you want to return to slowly.', progress: 68, color: '#d9c6b4' },
  { title: 'Field Notes', author: 'Read Bloom Library', category: 'Essays', description: 'Small observations collected for curious readers.', progress: 24, color: '#b7d0b9' },
];
const LIBRARY_KEY = '@read-bloom/library';

export default function App() {
  const [books, setBooks] = useState(starterBooks);
  const [libraryReady, setLibraryReady] = useState(false);
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('All');
  const [screen, setScreen] = useState<'library' | 'favorites' | 'notes' | 'reader'>('library');
  const [selected, setSelected] = useState<Book | null>(null);
  const [importing, setImporting] = useState(false);
  const [update, setUpdate] = useState<{ version: string; url: string; notes?: string } | null>(null);
  const currentVersion = Application.nativeApplicationVersion || '0.2.2';
  useEffect(() => {
    AsyncStorage.getItem(LIBRARY_KEY).then(raw => {
      if (raw) setBooks(JSON.parse(raw));
      setLibraryReady(true);
    }).catch(() => setLibraryReady(true));
  }, []);
  useEffect(() => {
    if (libraryReady) AsyncStorage.setItem(LIBRARY_KEY, JSON.stringify(books)).catch(() => undefined);
  }, [books, libraryReady]);
  const categories = ['All', ...Array.from(new Set(books.map(book => book.category)))];
  const visible = useMemo(() => books.filter(book => (screen !== 'favorites' || book.favorite) && (category === 'All' || book.category === category) && `${book.title} ${book.author}`.toLowerCase().includes(query.toLowerCase())), [books, category, query, screen]);
  const openBook = (book: Book) => { setSelected(book); setScreen('reader'); };
  const importPdf = async () => {
    if (importing) return;
    setImporting(true);
    try {
      const result = await DocumentPicker.getDocumentAsync({ type: 'application/pdf', copyToCacheDirectory: true, multiple: false });
      const asset = result.canceled ? undefined : result.assets?.[0];
      if (asset?.uri) {
        const title = asset.name.replace(/\.pdf$/i, '') || 'Imported book';
        const book: Book = { title, author: 'Imported PDF', category: 'Imported', description: 'A book from your device, ready to read.', progress: 0, color: '#c9bdf2', uri: asset.uri };
        setBooks(current => [book, ...current.filter(item => item.uri !== asset.uri)]);
      }
    } finally { setImporting(false); }
  };
  useEffect(() => {
    let active = true;
    fetch('https://api.github.com/repos/Jenggo-commit/Read-Bloom/releases/latest', { headers: { Accept: 'application/vnd.github+json' } })
      .then(response => response.ok ? response.json() : null)
      .then(release => {
        if (!active || !release?.tag_name) return;
        const latest = release.tag_name.replace(/^v/, '');
        const newer = latest.localeCompare(currentVersion, undefined, { numeric: true, sensitivity: 'base' }) > 0;
        if (newer) setUpdate({ version: latest, url: 'https://github.com/Jenggo-commit/Read-Bloom/releases/latest/download/ReadBloom-Android.apk', notes: release.name });
      })
      .catch(() => undefined);
    return () => { active = false; };
  }, [currentVersion]);
  if (screen === 'reader' && selected) return <Reader book={selected} back={() => setScreen('library')} />;
  return (
    <SafeAreaProvider><SafeAreaView style={styles.container} edges={['top', 'left', 'right']}><StatusBar style="dark" />
      <Modal visible={Boolean(update)} transparent animationType="fade" onRequestClose={() => setUpdate(null)}><View style={styles.modalBackdrop}><View style={styles.updateCard}><Text style={styles.eyebrow}>A NEW EDITION IS READY</Text><Text style={styles.updateTitle}>Read Bloom {update?.version}</Text><Text style={styles.updateText}>You are using {currentVersion}. Download the latest release to keep your reader up to date.</Text><Pressable style={styles.updateButton} onPress={() => update && Linking.openURL(update.url)}><Text style={styles.updateButtonText}>View update</Text></Pressable><Pressable style={styles.laterButton} onPress={() => setUpdate(null)}><Text style={styles.laterText}>Maybe later</Text></Pressable></View></View></Modal>
      <View style={styles.header}><View style={styles.headerCopy}><Text style={styles.eyebrow}>YOUR LIBRARY</Text><Text style={styles.heading}>Your reading room</Text><Text style={styles.subtitle}>A little space for your favorite stories.</Text></View><Pressable onPress={importPdf} style={styles.importButton}>{importing ? <ActivityIndicator color="#fff" /> : <Text style={styles.importText}>＋ Import</Text>}</Pressable></View>
      <View style={styles.search}><Text style={styles.searchIcon}>⌕</Text><TextInput value={query} onChangeText={setQuery} placeholder="Search books or authors" placeholderTextColor="#9b8f86" style={styles.searchInput} /></View>
      <ScrollView horizontal style={styles.filterStrip} showsHorizontalScrollIndicator={false} contentContainerStyle={styles.filters}>{categories.map(item => <Pressable key={item} onPress={() => setCategory(item)} style={[styles.filter, category === item && styles.filterActive]}><Text style={[styles.filterText, category === item && styles.filterTextActive]}>{item}</Text></Pressable>)}</ScrollView>
      <ScrollView contentContainerStyle={styles.content}><Text style={styles.sectionTitle}>{screen === 'favorites' ? 'Favorites' : screen === 'notes' ? 'Books with notes' : 'Continue reading'}</Text>{visible.map(book => <BookCard key={book.title} book={book} onOpen={() => openBook(book)} onFavorite={() => setBooks(current => current.map(item => item.title === book.title ? {...item, favorite: !item.favorite} : item))} />)}{visible.length === 0 && <Text style={styles.empty}>Nothing here yet. Import a book or try another filter.</Text>}</ScrollView>
      <View style={styles.nav}>{[['library','⌂','Library'],['favorites','☆','Favorites'],['notes','✎','Notes']].map(([key, icon, label]) => <Pressable key={key} onPress={() => setScreen(key as any)} style={styles.navItem}><Text style={[styles.navIcon, screen === key && styles.navActive]}>{icon}</Text><Text style={[styles.navLabel, screen === key && styles.navActive]}>{label}</Text></Pressable>)}</View>
    </SafeAreaView></SafeAreaProvider>
  );
}

function BookCard({ book, onOpen, onFavorite }: { book: Book; onOpen: () => void; onFavorite: () => void }) { return <Pressable onPress={onOpen} style={({pressed}) => [styles.card, pressed && styles.cardPressed]}><View style={[styles.cover, {backgroundColor: book.color}]}><Text style={styles.coverTitle}>{book.title}</Text></View><View style={styles.cardBody}><Text style={styles.bookTitle}>{book.title}</Text><Text style={styles.author}>{book.author}</Text><Text style={styles.description} numberOfLines={2}>{book.description}</Text><View style={styles.progressTrack}><View style={[styles.progress, {width: `${book.progress}%`}]} /></View><View style={styles.cardFooter}><Text style={styles.meta}>{book.progress}% read</Text><Pressable onPress={onFavorite}><Text style={styles.favorite}>{book.favorite ? '★' : '☆'}</Text></Pressable></View></View></Pressable>; }

function Reader({ book, back }: { book: Book; back: () => void }) {
  return <SafeAreaView style={styles.container}><View style={styles.readerTop}><Pressable onPress={back}><Text style={styles.back}>‹ Library</Text></Pressable><Text style={styles.meta}>{book.uri ? 'PDF reader' : 'Preview'}</Text></View>
    {book.uri ? <Pdf source={{ uri: book.uri }} style={styles.pdf} trustAllCerts={false} onError={() => {}} /> : <ScrollView contentContainerStyle={styles.reader}><Text style={styles.readerCategory}>{book.category.toUpperCase()}</Text><Text style={styles.readerTitle}>{book.title}</Text><Text style={styles.readerAuthor}>{book.author}</Text><View style={styles.rule} /><Text style={styles.readerText}>Import a PDF to read it here in a focused, comfortable layout. Your progress, notes, highlights, and bookmarks stay on your device.</Text></ScrollView>}
  </SafeAreaView>;
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f8f4ee' },
  header: { paddingHorizontal: 18, paddingTop: 16, paddingBottom: 14, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', gap: 10 }, headerCopy: { flex: 1, minWidth: 0 },
  eyebrow: { color: '#b96556', fontSize: 11, fontWeight: '700', letterSpacing: 2 }, heading: { color: '#29243c', fontFamily: 'serif', fontSize: 31, fontWeight: '700', marginTop: 6 }, subtitle: { color: '#857a70', fontSize: 13, marginTop: 5 },
  importButton: { backgroundColor: '#b96556', paddingHorizontal: 13, paddingVertical: 11, borderRadius: 10, minWidth: 92, alignItems: 'center', marginTop: 2 }, importText: { color: '#fff', fontWeight: '700', fontSize: 13 },
  search: { marginHorizontal: 22, backgroundColor: '#fffdfa', borderColor: '#e9dfd2', borderWidth: 1, borderRadius: 12, flexDirection: 'row', alignItems: 'center', paddingHorizontal: 13 }, searchIcon: { color: '#857a70', fontSize: 22 }, searchInput: { flex: 1, paddingVertical: 12, paddingHorizontal: 8, color: '#29243c' },
  filterStrip: { height: 58, flexGrow: 0 }, filters: { paddingHorizontal: 18, paddingVertical: 10, gap: 8, alignItems: 'center' }, filter: { height: 38, paddingHorizontal: 14, borderRadius: 20, backgroundColor: '#f3ece3', alignItems: 'center', justifyContent: 'center' }, filterActive: { backgroundColor: '#eadbd5' }, filterText: { color: '#857a70', fontSize: 12 }, filterTextActive: { color: '#b96556', fontWeight: '700' },
  content: { paddingHorizontal: 22, paddingBottom: 110 }, sectionTitle: { color: '#29243c', fontFamily: 'serif', fontSize: 22, fontWeight: '700', marginBottom: 14 }, empty: { color: '#857a70', textAlign: 'center', marginTop: 50 },
  card: { backgroundColor: '#fffdfa', borderColor: '#e9dfd2', borderWidth: 1, borderRadius: 16, padding: 12, marginBottom: 14, flexDirection: 'row', shadowColor: '#5b4a2a', shadowOpacity: .08, shadowRadius: 10, shadowOffset: {width: 0, height: 4}, elevation: 2 }, cardPressed: { transform: [{scale: .98}] }, cover: { width: 92, height: 128, borderRadius: 10, padding: 10, justifyContent: 'flex-end' }, coverTitle: { color: '#29243c', fontFamily: 'serif', fontSize: 17, fontWeight: '700' }, cardBody: { flex: 1, paddingLeft: 14, justifyContent: 'center' }, bookTitle: { color: '#29243c', fontSize: 16, fontWeight: '700' }, author: { color: '#857a70', fontSize: 12, marginTop: 3 }, description: { color: '#857a70', fontSize: 12, lineHeight: 17, marginTop: 7 }, progressTrack: { height: 4, backgroundColor: '#f1ebe4', borderRadius: 2, marginTop: 10 }, progress: { height: 4, backgroundColor: '#b96556', borderRadius: 2 }, cardFooter: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: 7 }, meta: { color: '#857a70', fontSize: 11 }, favorite: { color: '#b96556', fontSize: 22 },
  nav: { position: 'absolute', bottom: 0, left: 0, right: 0, height: 76, backgroundColor: '#f0e8dc', borderTopColor: '#e9dfd2', borderTopWidth: 1, flexDirection: 'row', justifyContent: 'space-around', paddingTop: 10 }, navItem: { alignItems: 'center', gap: 3 }, navIcon: { color: '#857a70', fontSize: 22 }, navLabel: { color: '#857a70', fontSize: 11 }, navActive: { color: '#b96556', fontWeight: '700' },
  readerTop: { flexDirection: 'row', justifyContent: 'space-between', padding: 18 }, back: { color: '#b96556', fontSize: 16, fontWeight: '700' }, pdf: { flex: 1, width: '100%', backgroundColor: '#eee9e1' }, reader: { padding: 30, alignItems: 'center' }, readerCategory: { color: '#b96556', letterSpacing: 2, fontSize: 11, fontWeight: '700' }, readerTitle: { color: '#29243c', fontFamily: 'serif', fontSize: 34, fontWeight: '700', textAlign: 'center', marginTop: 16 }, readerAuthor: { color: '#857a70', marginTop: 7 }, rule: { width: 48, height: 1, backgroundColor: '#b96556', marginVertical: 28 }, readerText: { color: '#4c4555', fontFamily: 'serif', fontSize: 18, lineHeight: 30, marginBottom: 24 },
  modalBackdrop: { flex: 1, backgroundColor: 'rgba(41,36,60,.32)', justifyContent: 'center', padding: 24 }, updateCard: { backgroundColor: '#fffdfa', borderRadius: 18, borderColor: '#e9dfd2', borderWidth: 1, padding: 24 }, updateTitle: { color: '#29243c', fontFamily: 'serif', fontSize: 28, fontWeight: '700', marginTop: 8 }, updateText: { color: '#857a70', fontSize: 15, lineHeight: 22, marginTop: 10 }, updateButton: { backgroundColor: '#b96556', borderRadius: 10, alignItems: 'center', paddingVertical: 13, marginTop: 20 }, updateButtonText: { color: '#fff', fontWeight: '700' }, laterButton: { alignItems: 'center', paddingVertical: 12 }, laterText: { color: '#857a70', fontWeight: '600' },
});
